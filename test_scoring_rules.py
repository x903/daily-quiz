"""回归测试：全站统一计分规则 —— 答对 1 题得 1 分、答错（含多选漏选）得 0 分。

直接运行：``python test_scoring_rules.py``

覆盖：
1. 每日答题（随机 10 题）每题 1 分、满分 10 分；
2. 旧版按日期每日答题（points_ledger）同样每题 1 分，多选必须完全匹配；
3. 模拟考每题 1 分、答错 / 多选漏选 0 分，积分与榜单最高分均为答对题数；
4. 题库 / 考试规则必须满足「满分 = 总题数」，否则拒绝保存。
"""
from __future__ import annotations

import tempfile
from pathlib import Path

import models

_TMP_DIR = Path(tempfile.mkdtemp(prefix="daily_quiz_scoring_"))
models.DB_PATH = _TMP_DIR / "quiz.db"

import auth  # noqa: E402
import bank  # noqa: E402
import points  # noqa: E402
import practice_bank  # noqa: E402
import quiz_logic  # noqa: E402
import quiz_service  # noqa: E402
import test_support  # noqa: E402
from app import app  # noqa: E402

CERT_PATH = "aliyun/acp/cloud"


def setup() -> None:
    models.init_db()
    auth.create_default_users()


def make_question(bank_id: int, qtype: str, answer: str, index: int) -> int:
    created = practice_bank.add_question(bank_id, {
        "type": qtype,
        "question": f"计分测试第 {index} 题：以下哪个选项正确？",
        "options": {"A": "选项甲", "B": "选项乙", "C": "选项丙", "D": "选项丁"},
        "answer": answer,
        "explanation": "计分测试解析",
    })
    return int(created["id"]) if isinstance(created, dict) else int(created)


def check_constants() -> None:
    assert points.POINTS_PER_CORRECT == 1
    assert quiz_service.POINTS_PER_QUESTION == 1
    print("1) 每日答题 / 积分流水每题 1 分常量正确  ✅")


def check_daily_quiz_legacy() -> None:
    """旧版按日期每日答题：答对 1 题 1 分，多选漏选 / 错选不得分。"""
    assert quiz_logic.judge("single", ["A"], ["A"]) is True
    assert quiz_logic.judge("single", ["A"], ["B"]) is False
    assert quiz_logic.judge("single", ["A"], []) is False
    assert quiz_logic.judge("multiple", ["A", "B"], ["B", "A"]) is True
    assert quiz_logic.judge("multiple", ["A", "B"], ["A"]) is False, "多选漏选不得分"
    assert quiz_logic.judge("multiple", ["A", "B"], ["A", "B", "C"]) is False

    set_id = models.create_daily_set("2026-12-15", "计分规则测试", 1, "pending")
    conn = models.get_conn()
    try:
        with conn:
            earned = points.award_for_quiz(
                conn, user_id=int(models.get_user_by_username("user")["id"]),
                set_id=set_id, record_id=0, set_date="2026-12-15",
                correct=7, total=10, earned_at="2026-12-15 10:00:00",
            )
    finally:
        conn.close()
    assert earned == 7, earned
    print("2) 旧版每日答题：7 题答对 = 7 分，多选漏选 / 错选 0 分  ✅")


def check_mock_exam() -> None:
    created = practice_bank.create_bank({
        "name": "计分规则测试卷", "slug": "scoring-rule-test",
        "cert_path": CERT_PATH, "level_tag": "基础", "difficulty": "中等",
        "rule_code": "custom", "total_questions": 4, "single_count": 3,
        "multiple_count": 1, "total_score": 4, "pass_score": 3,
        "duration_minutes": 15,
    })
    qids = [
        make_question(created["id"], "single", "A", 1),
        make_question(created["id"], "single", "A", 2),
        make_question(created["id"], "single", "A", 3),
        make_question(created["id"], "multiple", "A,B", 4),
    ]
    assert practice_bank.set_bank_status(created["id"], "published")["status"] == "published"

    client = app.test_client()
    assert test_support.login(client, "user", "user123").status_code == 302
    start = client.post("/api/practice/banks/scoring-rule-test/start",
                        json={"restart": True}).get_json()["data"]
    assert start["bank"]["total_score"] == 4 and start["bank"]["pass_score"] == 3
    token = start["token"]

    # 第 1 题答对；第 2 题答错；第 3 题答对；第 4 题多选只选 A（漏选算错）
    for qid, answer in ((qids[0], ["A"]), (qids[1], ["B"]),
                        (qids[2], ["A"]), (qids[3], ["A"])):
        r = client.post(f"/api/practice/sessions/{token}/answer",
                        json={"question_id": qid, "answer": answer})
        assert r.status_code == 200, r.get_data(as_text=True)

    result = client.post(f"/api/practice/sessions/{token}/submit",
                         json={"reason": "manual"}).get_json()["data"]["result"]
    assert result["correct"] == 2 and result["total"] == 4
    assert result["score"] == 2.0, result["score"]
    assert result["points_awarded"] == 2, result["points_awarded"]
    assert result["total_score"] == 4 and result["pass_score"] == 3
    assert result["passed"] is False
    assert result["wrong_count"] == 2, "答错 1 题 + 多选漏选 1 题均为 0 分"

    uid = int(models.get_user_by_username("user")["id"])
    row = bank.user_rank("day", uid)
    assert row and row["points"] == 2 and row["best_score"] == 2, row
    print("3) 模拟考题每题 1 分：2 对 2 错 = 2 分（多选漏选 0 分），积分/榜单一致  ✅")


def check_validation() -> None:
    try:
        practice_bank.create_bank({
            "name": "非法满分测试卷", "slug": "bad-score-test",
            "cert_path": CERT_PATH, "rule_code": "custom",
            "total_questions": 4, "single_count": 4, "multiple_count": 0,
            "total_score": 100, "pass_score": 80, "duration_minutes": 10,
        })
        raise AssertionError("满分不等于总题数应被拒绝")
    except practice_bank.PracticeError as exc:
        assert "满分必须等于总题数" in exc.message, exc.message

    try:
        practice_bank.save_rule("bad-score-rule", {
            "name": "非法规则", "total_questions": 10, "single_count": 10,
            "multiple_count": 0, "total_score": 100, "pass_score": 80,
            "duration_minutes": 30,
        })
        raise AssertionError("规则满分不等于总题数应被拒绝")
    except practice_bank.PracticeError as exc:
        assert "满分必须等于总题数" in exc.message, exc.message
    print("4) 题库 / 考试规则「满分 = 总题数」校验生效，非 1 分/题被拒绝  ✅")


def main() -> None:
    setup()
    check_constants()
    check_daily_quiz_legacy()
    check_mock_exam()
    check_validation()
    print("\n全部通过：每日答题与模拟考统一为答对 1 题得 1 分、答错 0 分  ✅")


if __name__ == "__main__":
    main()
