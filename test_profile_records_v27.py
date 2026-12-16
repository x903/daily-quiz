"""v2.7 回归测试：个人中心合并答题记录 + 榜单口径统一。

使用独立临时 SQLite 库，不触碰 data/quiz.db。直接运行：
    .venv/Scripts/python.exe test_profile_records_v27.py

覆盖（PRD v2.7 验收 TC-01 ~ TC-11）：
1. 只有模拟考/按大纲练习、没有每日答题时：学习数据仍能统计（次数/最高分/正确率）；
2. 最近答题 / 历史答题记录合并每日答题 + 模拟考 + 按大纲练习，按时间倒序并带类型标签；
3. 满分王者：单次 10 题全对（满分 10 分）与 100 题全对（满分 100 分）均点亮；未全对不点亮；
4. 日榜 / 周榜 / 总榜 = 所有种类合并积分；
5. 总榜在 points_ledger 存在旧数据时仍以 rankings 月榜为准，不丢模拟考/按大纲积分；
6. /profile 页面展示合并后的统计、记录与类型标签。
"""
from __future__ import annotations

import json
import shutil
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import models

_TMP_DIR = Path(tempfile.mkdtemp(prefix="daily_quiz_v27_"))
models.DB_PATH = _TMP_DIR / "quiz.db"

import auth  # noqa: E402
import bank  # noqa: E402
import practice_bank  # noqa: E402
import test_support  # noqa: E402
from app import app  # noqa: E402

CERT_PATH = "aliyun/acp/cloud"


def setup() -> None:
    models.init_db()
    auth.create_default_users()


def uid(username: str = "user") -> int:
    return int(models.get_user_by_username(username)["id"])


def user_client(username: str = "user", password: str = "user123"):
    client = app.test_client()
    assert test_support.login(client, username, password).status_code == 302
    return client


def make_bank(slug: str, count: int) -> dict:
    created = practice_bank.create_bank({
        "name": "v27 测试题库 " + slug,
        "slug": slug,
        "cert_path": CERT_PATH,
        "level_tag": "基础",
        "difficulty": "中等",
        "rule_code": "custom",
        "total_questions": count,
        "single_count": count,
        "multiple_count": 0,
        "total_score": count,
        "pass_score": int(round(count * 0.6)),
        "duration_minutes": 60,
    })
    for index in range(count):
        practice_bank.add_question(created["id"], {
            "type": "single",
            "question": f"{slug} 第 {index + 1} 题：以下哪个选项是正确答案？",
            "options": {"A": "选项甲", "B": "选项乙", "C": "选项丙", "D": "选项丁"},
            "answer": ["A"],
            "explanation": "解析：本测试题库正确答案统一为 A。",
        })
    practice_bank.set_bank_status(created["id"], "published")
    return practice_bank.get_bank(created["id"], by_id=True)


def do_exam(client, bank_row: dict, correct_count: int | None = None) -> dict:
    """完整跑一场模拟考并交卷，返回 result。"""
    res = client.post(f"/api/practice/banks/{bank_row['slug']}/start", json={"restart": True})
    assert res.status_code == 200, res.get_data(as_text=True)
    session = res.get_json()["data"]
    questions = session["questions"]
    if correct_count is None:
        correct_count = len(questions)
    for q in questions[:correct_count]:
        r = client.post(
            f"/api/practice/sessions/{session['token']}/answer",
            json={"question_id": q["id"], "answer": ["A"]},
        )
        assert r.status_code == 200, r.get_data(as_text=True)
    sub = client.post(f"/api/practice/sessions/{session['token']}/submit", json={"reason": "manual"})
    assert sub.status_code == 200, sub.get_data(as_text=True)
    return sub.get_json()["data"]["result"]


def add_daily_record(user_id: int, finished_at: str, correct: int = 9, total: int = 10) -> int:
    conn = models.get_conn()
    try:
        cat = dict(conn.execute(
            "SELECT * FROM cert_categories WHERE path_slug = ?", (CERT_PATH,)
        ).fetchone())
    finally:
        conn.close()
    return bank.save_quiz_record(
        user_id=user_id, category=cat, question_ids=[], answers={},
        total=total, correct=correct, score=correct,
        accuracy=round(correct / total, 4), duration=100,
        started_at=finished_at, finished_at=finished_at,
    )


def add_syllabus_session(user_id: int, bank_row: dict) -> int:
    """落一场按大纲练习场次（scope_json.type='syllabus'），走真实 finalize 判分与积分。"""
    conn = models.get_conn()
    try:
        rows = conn.execute(
            "SELECT id FROM bank_questions WHERE bank_id = ? ORDER BY id", (int(bank_row["id"]),)
        ).fetchall()
        qids = [int(r["id"]) for r in rows]
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        answers = {str(qid): ["A"] for qid in qids}
        scope = {"type": "syllabus", "syllabus_id": 2, "cert_path": CERT_PATH,
                 "domain_codes": ["D1"], "count": len(qids)}
        cur = conn.execute(
            "INSERT INTO bank_practice_sessions (token, bank_id, syllabus_id, user_id, "
            "question_ids, scope_json, answers, total, answered, correct, score, accuracy, "
            "status, current_index, started_at, deadline_at, finished_at, duration, "
            "submit_reason, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, 0, 0, 0, 'ongoing', 0, "
            "?, '', '', 0, '', ?)",
            (f"v27-syl-{bank_row['id']}", int(bank_row["id"]), 2, int(user_id),
             json.dumps(qids), json.dumps(scope, ensure_ascii=False),
             json.dumps(answers), len(qids), now, now),
        )
        session_id = int(cur.lastrowid)
        conn.commit()
    finally:
        conn.close()
    practice_bank.finalize({"id": session_id})
    return session_id


def check_only_practice_user_has_stats() -> None:
    """TC-01/TC-02/TC-03：只有模拟考/大纲练习的用户，学习数据与记录列表应有值。"""
    assert auth.register_user("v27solo", "V27pass12345")
    client = user_client("v27solo", "V27pass12345")
    solo_id = uid("v27solo")
    solo_bank = make_bank("v27-solo3", 3)
    do_exam(client, solo_bank)

    stats = bank.user_stats(solo_id)
    assert stats["times"] == 1 and stats["daily_times"] == 0 and stats["exam_times"] == 1
    assert stats["best"] == 3 and stats["correct"] == 3 and stats["total"] == 3
    assert abs(stats["avg_accuracy"] - 1.0) < 1e-6

    records = bank.list_user_records(solo_id, 50)
    assert len(records) == 1, "模拟考记录应进入历史答题记录"
    assert records[0]["kind"] == "practice" and records[0]["kind_label"] == "模拟考"
    assert records[0]["score"] == 3 and records[0]["cert_name"] == solo_bank["name"]

    badges = {b["code"]: b for b in bank.badges_for(solo_id)}
    assert badges["first_quiz"]["earned"] and badges["perfect"]["earned"], "3 题全对应点亮满分王者"

    page = client.get("/profile").get_data(as_text=True)
    assert "模拟考" in page and "共 1 次" in page and "每日答题 0 次 · 模拟考/按大纲 1 场" in page
    print("1) 只有模拟考的用户：学习数据/最近答题/历史记录均有值，类型标签=模拟考  ✅")


def check_merged_stats_records_and_badges() -> None:
    client = user_client()
    user_id = uid()
    now = datetime.now()
    daily_time = (now - timedelta(minutes=30)).strftime("%Y-%m-%d %H:%M:%S")

    # 每日答题 9/10（未全对）：满分王者未点亮
    add_daily_record(user_id, daily_time, correct=9, total=10)
    stats = bank.user_stats(user_id)
    assert stats["times"] == 1 and stats["best"] == 9 and stats["correct"] == 9
    badges = {b["code"]: b for b in bank.badges_for(user_id)}
    assert badges["first_quiz"]["earned"] and not badges["perfect"]["earned"], \
        "9/10 未全对不应点亮满分王者"

    # 模拟考 10 题全对（满分 10 分）→ 点亮满分王者
    bank10 = make_bank("v27-mock10", 10)
    result = do_exam(client, bank10)
    assert result["correct"] == 10 and float(result["score"]) == 10.0
    stats = bank.user_stats(user_id)
    assert stats["times"] == 2 and stats["best"] == 10
    assert stats["daily_times"] == 1 and stats["exam_times"] == 1
    assert stats["correct"] == 19 and stats["total"] == 20
    assert abs(stats["avg_accuracy"] - 0.95) < 1e-6
    badges = {b["code"]: b for b in bank.badges_for(user_id)}
    assert badges["perfect"]["earned"], "模拟考 10 题全对（满分 10 分）应点亮满分王者"

    # 模拟考 100 题全对（满分 100 分）→ 最高分按单次原始分数取 100
    bank100 = make_bank("v27-mock100", 100)
    result = do_exam(client, bank100)
    assert result["correct"] == 100 and float(result["score"]) == 100.0
    stats = bank.user_stats(user_id)
    assert stats["times"] == 3 and stats["best"] == 100
    assert stats["exam_times"] == 2
    assert stats["correct"] == 119 and stats["total"] == 120
    assert abs(stats["avg_accuracy"] - round(119 / 120, 4)) < 1e-6

    # 按大纲练习 5 题全对：计入次数、记录与榜单
    bank5 = make_bank("v27-syl5", 5)
    add_syllabus_session(user_id, bank5)
    stats = bank.user_stats(user_id)
    assert stats["times"] == 4 and stats["exam_times"] == 3 and stats["daily_times"] == 1
    assert stats["correct"] == 124 and stats["total"] == 125
    assert stats["best"] == 100
    assert stats["points"] == 124, stats["points"]  # 9 + 10 + 100 + 5
    print("2) 合并统计：次数/最高分/正确率/答对数按每日答题 + 模拟考 + 按大纲练习合并  ✅")

    # 记录列表合并：类型齐全、按完成时间倒序
    records = bank.list_user_records(user_id, 50)
    kinds = [r["kind"] for r in records]
    assert len(records) == 4, records
    assert kinds.count("daily") == 1 and kinds.count("practice") == 2 and kinds.count("syllabus") == 1
    labels = {r["kind"]: r["kind_label"] for r in records}
    assert labels == {"daily": "每日答题", "practice": "模拟考", "syllabus": "按大纲练习"}
    times = [r["finished_at"] for r in records]
    assert times == sorted(times, reverse=True), "记录应按完成时间倒序"
    assert records[-1]["kind"] == "daily" and records[-1]["score"] == 9
    assert any(r["kind"] == "syllabus" and r["cert_name"] == bank5["name"] for r in records)
    recent = bank.list_user_records(user_id, 5)
    assert len(recent) == 4 and [r["kind"] for r in recent] == kinds
    print("3) 最近答题 / 历史记录：合并三类来源、时间倒序、类型标签正确  ✅")

    # 榜单合并：日榜 / 周榜 / 总榜都是所有种类积分之和
    for period in ("day", "week", "total"):
        rows = bank.top_ranking(period, 10)
        me = next((r for r in rows if int(r["user_id"]) == user_id), None)
        assert me is not None, f"{period} 榜缺少当前用户"
        assert me["points"] == 124, f"{period} 榜应为全种类合计 124，实际 {me['points']}"
        assert me["quiz_count"] == 4, f"{period} 榜次数应为 4，实际 {me['quiz_count']}"
        rank = bank.user_rank(period, user_id)
        assert rank["points"] == 124 and rank["rank"] == 1
    print("4) 日榜 / 周榜 / 总榜：每日答题 + 模拟考 + 按大纲练习积分合并  ✅")

    # 总榜防回退：points_ledger 出现旧链路数据时，总榜仍以 rankings 月榜为准
    conn = models.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO daily_sets (date, title, total_sets, status, created_at) "
            "VALUES (?, 'v27 旧链路题库', 1, 'completed', ?)",
            (now.strftime("%Y-%m-%d"), now.strftime("%Y-%m-%d %H:%M:%S")),
        )
        set_id = int(cur.lastrowid)
        conn.execute(
            "INSERT INTO points_ledger (user_id, daily_set_id, record_id, earned_date, set_date, "
            "points, correct, total, source, created_at) VALUES (?, ?, 1, ?, ?, 50, 50, 50, 'quiz', ?)",
            (user_id, set_id, now.strftime("%Y-%m-%d"), now.strftime("%Y-%m-%d"),
             now.strftime("%Y-%m-%d %H:%M:%S")),
        )
        conn.commit()
    finally:
        conn.close()
    total_rows = bank.top_ranking("total", 10)
    me = next(r for r in total_rows if int(r["user_id"]) == user_id)
    assert me["points"] == 124, f"总榜不应因 points_ledger 有数据而切换口径：{me['points']}"
    assert bank.user_rank("total", user_id)["points"] == 124
    print("5) 总榜在 points_ledger 有旧数据时仍按 rankings 月榜累计（含模拟考/大纲积分）  ✅")

    # /profile 页面展示
    page = client.get("/profile").get_data(as_text=True)
    assert "每日答题 1 次 · 模拟考/按大纲 3 场" in page
    assert "共 4 次" in page
    assert "按大纲练习" in page and "模拟考" in page and "每日答题" in page
    assert "单次答题最高" in page and "满分王者" in page
    assert bank5["name"] in page
    print("6) /profile 展示合并后的学习数据、记录与类型标签  ✅")


def main() -> None:
    setup()
    try:
        check_only_practice_user_has_stats()
        check_merged_stats_records_and_badges()
        print("\nRESULT: PASS — v2.7 个人中心记录合并与榜单口径全部通过")
    finally:
        shutil.rmtree(_TMP_DIR, ignore_errors=True)


if __name__ == "__main__":
    main()
