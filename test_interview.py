"""回归测试：运维面试题库（三模块 P0 —— 面试部分）。

使用独立临时 SQLite 库，不触碰 data/quiz.db。直接运行：
    python test_interview.py

覆盖：
1. 面试题 Markdown 解析导入：生成 bank_mode='interview' 的已发布题库（open 题型，
   answer_md / key_points / follow_ups 落库），重复导入同名文件不增库、不误删同名模拟考卷；
2. 隔离：面试题不进认证页题库卡片、不进每日答题抽题池、不计入 _platform_stats 与
   bank.counts_by_path 的认证题量；/cert/interview/* 301 到 /interview/*；
3. 页面：/interview、/interview/<slug>、登录后 /practice（未登录 302 到 /login?next=）；
   题干与考点公开、HTML 与公开接口永不出现答案标记文本；
4. 接口安全：未登录 reveal / ratings / progress 401 + LOGIN_REQUIRED + login_url；
   登录后 reveal 200 且带答案；rating 非法值 400、不存在题目 404；
5. 算法：自评 1/3 的复习间隔为 1/30 天（误差 < 60s）；幂等 upsert 保留一行且
   rating_count 累加；掌握度分母为方向总题数；组卷「到期 → 未自评 → 薄弱优先」，
   且先洗牌后分页（15 次抽题覆盖题目数 > 单次页大小）；
6. 数据：删除题库后 interview_ratings 级联删除；admin 导入接口按 bank_mode 隔离；
7. 认证页差异化：Linux 基金会 / 红帽声明条与 CKS / RHCE 前置提示；SEO sitemap 17 条新 URL
   （认证 10 + 面试 7），/practice 不收录且 noindex。
"""
from __future__ import annotations

import json
import shutil
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import models

_TMP_DIR = Path(tempfile.mkdtemp(prefix="daily_quiz_interview_"))
models.DB_PATH = _TMP_DIR / "quiz.db"

import auth  # noqa: E402
import bank  # noqa: E402
import catalog  # noqa: E402
import interview  # noqa: E402
import practice_bank  # noqa: E402
import test_support  # noqa: E402
import web_site  # noqa: E402
from app import app  # noqa: E402

MARKER = "REVEAL_MARKER_9f3a"
TIME_FMT = "%Y-%m-%d %H:%M:%S"


def build_markdown(count: int = 10, marker: str = MARKER, direction: str = "Kubernetes 云原生",
                   prefix: str = "K8s") -> str:
    parts = [f"## {direction}", ""]
    for i in range(1, count + 1):
        parts += [
            f"### Q{i} {prefix} 面试题 {i}：线上场景 {i} 如何排查？",
            "",
            "- 考点：排障 / 调度",
            "- 难度：进阶",
            "",
            "**参考答案**",
            f"{marker} 参考答案 {i}：先分层定位，再看事件与日志。",
            "",
            "```",
            f"kubectl describe pod demo-{i} -n prod",
            "```",
            "",
            "还要检查探针配置。",
            "",
            "**关键点**",
            f"- 关键点 A{i}",
            f"- 关键点 B{i}",
            "",
            "**追问**",
            f"- 追问 {i}",
            "",
        ]
    return "\n".join(parts)


def user_client():
    client = app.test_client()
    assert test_support.login(client, "user", "user123").status_code == 302
    return client


def admin_client():
    client = app.test_client()
    assert test_support.login(client, "admin", "admin123").status_code == 302
    return client


def parse_time(text: str) -> datetime:
    return datetime.strptime(text, TIME_FMT)


def approx_now_plus(text: str, days: int, tolerance: int = 60) -> bool:
    delta = abs((parse_time(text) - (datetime.now() + timedelta(days=days))).total_seconds())
    return delta < tolerance


def create_k8s_bank() -> dict:
    cat = bank.get_category_by_path("interview/k8s")
    assert cat and cat["vendor_slug"] == "interview", "面试方向应在 cert_categories 中播种"
    res = practice_bank.import_interview_as_bank(cat, build_markdown(), filename="k8s面试题.md")
    assert res["created"] and res["inserted"] == 10 and not res["failed"], res
    assert not res["publish_errors"], res["publish_errors"]
    return res


def ratings_count(user_id: int = 0, question_id: int = 0) -> int:
    conn = models.get_conn()
    try:
        if user_id and question_id:
            row = conn.execute(
                "SELECT COUNT(*) AS c FROM interview_ratings WHERE user_id = ? AND question_id = ?",
                (user_id, question_id),
            ).fetchone()
        else:
            row = conn.execute("SELECT COUNT(*) AS c FROM interview_ratings").fetchone()
        return int(row["c"])
    finally:
        conn.close()


def reset_ratings() -> None:
    conn = models.get_conn()
    try:
        conn.execute("DELETE FROM interview_ratings")
        conn.commit()
    finally:
        conn.close()


def seed_exam_bank(cert_path: str, name: str, slug: str, question: str) -> dict:
    """给新认证塞一个已发布的演示考卷，验证认证页展示题库卡片且无占位文案。"""
    created = practice_bank.create_bank({
        "name": name, "slug": slug, "cert_path": cert_path,
        "total_questions": 1, "single_count": 1, "multiple_count": 0,
        "total_score": 1, "pass_score": 1, "duration_minutes": 10,
    })
    practice_bank.add_question(created["id"], {
        "type": "single", "question": question,
        "options": {"A": "选项 A", "B": "选项 B", "C": "选项 C", "D": "选项 D"},
        "answer": "A", "explanation": "演示解析",
    })
    practice_bank.set_bank_status(created["id"], "published")
    return created


def question_ids(slug: str = "k8s") -> list[int]:
    conn = models.get_conn()
    try:
        rows = conn.execute(
            "SELECT bq.id FROM bank_questions bq JOIN question_banks b ON b.id = bq.bank_id "
            "WHERE b.cert_path = ? AND b.bank_mode = 'interview' AND b.status = 'published' "
            "AND bq.status = 'active' ORDER BY bq.id",
            (f"interview/{slug}",),
        ).fetchall()
        return [int(r["id"]) for r in rows]
    finally:
        conn.close()


try:
    models.init_db()
    auth.create_default_users()

    # ------------------------------------------------------------------ 1) 解析与导入
    imported = create_k8s_bank()
    k8s_bank = imported["bank"]
    assert k8s_bank["bank_mode"] == "interview", "面试题库必须标记 bank_mode=interview"
    assert k8s_bank["status"] == "published", "导入后应立即发布"
    assert k8s_bank["rule_name"] == "面试刷题" and k8s_bank["duration_minutes"] == 0

    qs = practice_bank.list_questions(k8s_bank["id"])
    assert len(qs) == 10 and all(q["type"] == "open" for q in qs), "面试题应全部为 open 题型"
    first = qs[0]
    assert MARKER in first["answer_md"], "参考答案应完整落库（含代码块）"
    assert "```" not in first["answer_md"] or "kubectl describe" in first["answer_md"]
    assert first["key_points"] == ["关键点 A1", "关键点 B1"], first["key_points"]
    assert first["follow_ups"] == ["追问 1"], first["follow_ups"]
    assert first["explanation"] == "排障 / 调度", "考点复用 explanation 存储"
    print("1) 面试题 Markdown 解析落库：open 题型 + answer_md / key_points / follow_ups ✅")

    # 重复导入同名文件：替换而非新增；同名的 exam 题库不受影响
    exam_guard = practice_bank.create_bank({
        "name": "k8s面试题", "cert_path": "interview/k8s", "bank_mode": "exam",
        "total_questions": 1, "single_count": 1, "multiple_count": 0,
        "total_score": 1, "pass_score": 1, "duration_minutes": 10,
    }, created_by=practice_bank.IMPORT_BANK_CREATOR)
    assert exam_guard["bank_mode"] == "exam"
    again = practice_bank.import_interview_as_bank(
        bank.get_category_by_path("interview/k8s"), build_markdown(), filename="k8s面试题.md",
    )
    assert again["created"] and again["inserted"] == 10
    conn = models.get_conn()
    try:
        n_interview = conn.execute(
            "SELECT COUNT(*) AS c FROM question_banks WHERE bank_mode = 'interview' "
            "AND cert_path = 'interview/k8s'"
        ).fetchone()["c"]
        n_guard = conn.execute(
            "SELECT COUNT(*) AS c FROM question_banks WHERE id = ?", (exam_guard["id"],)
        ).fetchone()["c"]
        n_bank_questions = conn.execute(
            "SELECT COUNT(*) AS c FROM bank_questions WHERE bank_id IN "
            "(SELECT id FROM question_banks WHERE bank_mode = 'interview')"
        ).fetchone()["c"]
    finally:
        conn.close()
    assert n_interview == 1, f"重复导入不应增加面试题库数量，实际 {n_interview}"
    assert n_bank_questions == 10, f"重复导入不应累积题目，实际 {n_bank_questions}"
    assert n_guard == 1, "同名 exam 题库不能被面试题导入误删"
    k8s_bank = again["bank"]
    print("2) 重复导入同名面试卷：题库数量与题量不增长，同名 exam 题库不受影响 ✅")

    # ------------------------------------------------------------------ 2) 隔离
    # 默认列表只返回 exam 题库；面试题库不出现在认证页题库卡片
    assert practice_bank.list_banks(cert_path="interview/k8s") == [], "认证页题库列表只应返回 exam"
    # 每日答题抽题池排除面试题
    assert practice_bank.count_bank_questions() == 0, "面试题不得进入每日答题抽题池"
    conn = models.get_conn()
    try:
        assert practice_bank._published_question_ids(conn, k8s_bank["category_id"]) == []
    finally:
        conn.close()
    counts = bank.counts_by_path()
    assert counts.get("interview/k8s", 0) == 0, "面试题不计入认证题量"
    assert sum(counts.values()) == 0, "认证题量总和不包含面试题"
    stats = web_site._platform_stats()
    assert stats["questions"] == 0 and stats["categories"] == 0, stats
    # 新建 exam 题库默认 bank_mode='exam'
    plain = practice_bank.create_bank({
        "name": "默认模式考卷", "cert_path": "aliyun/acp/cloud",
        "total_questions": 1, "single_count": 1, "multiple_count": 0,
        "total_score": 1, "pass_score": 1, "duration_minutes": 10,
    })
    assert plain["bank_mode"] == "exam", "exam 题库默认 bank_mode 必须为 exam"
    print("3) 隔离：面试题不进认证题库卡片 / 每日答题池 / 认证统计；exam 默认值不变 ✅")

    anon = app.test_client()
    user = user_client()
    admin = admin_client()

    # ------------------------------------------------------------------ 3) 页面
    home_html = anon.get("/interview").get_data(as_text=True)
    assert home_html.count("iv-direction-card") == 6, "/interview 应有 6 个方向卡片"
    for name in ("Linux 系统运维", "Kubernetes 云原生", "云平台", "网络与排障",
                 "DevOps / CI-CD", "数据库运维"):
        assert name in home_html, f"/interview 缺少方向：{name}"
    assert '<link rel="canonical" href="http://localhost/interview">' in home_html
    assert "index,follow" in home_html
    for slug in ("linux", "k8s", "cloud", "network", "devops", "db"):
        page = anon.get(f"/interview/{slug}")
        assert page.status_code == 200, f"/interview/{slug} -> {page.status_code}"
        html = page.get_data(as_text=True)
        assert MARKER not in html, f"/interview/{slug} 泄露答案标记"
        assert "index,follow" in html
        assert "noindex" not in html.split("<body", 1)[0], f"/interview/{slug} robots 应为 index,follow"
        assert f'<link rel="canonical" href="http://localhost/interview/{slug}">' in html

    k8s_html = anon.get("/interview/k8s").get_data(as_text=True)
    assert "K8s 面试题 1" in k8s_html and "K8s 面试题 10" in k8s_html, "方向页只列 k8s 题目"
    assert "Linux 面试题" not in k8s_html
    assert MARKER not in k8s_html, "游客页面不得包含答案正文"
    assert "登录后查看参考答案" in k8s_html, "游客页答案区应显示登录引导"
    assert 'data-answer hidden' not in k8s_html, "游客页不渲染答案容器"

    # 未登录访问刷题页 → 302 登录并保留 next
    r = anon.get("/interview/k8s/practice")
    assert r.status_code == 302, r.status_code
    assert "/login?next=%2Finterview%2Fk8s%2Fpractice" in r.headers["Location"], r.headers["Location"]
    r = anon.get("/interview/k8s/practice?q=123")
    assert r.status_code == 302
    assert "/login?next=%2Finterview%2Fk8s%2Fpractice%3Fq%3D123" in r.headers["Location"], r.headers["Location"]

    # 登录后刷题页 200，?q= 回填 initial_q 供自动展开；页面本身仍不含答案
    r = user.get("/interview/k8s/practice")
    assert r.status_code == 200
    practice_html = r.get_data(as_text=True)
    assert "iv-card-tpl" in practice_html and 'data-slug="k8s"' in practice_html
    assert MARKER not in practice_html
    target_qid = question_ids()[0]
    r = user.get(f"/interview/k8s/practice?q={target_qid}")
    html = r.get_data(as_text=True)
    assert r.status_code == 200 and f'data-initial-q="{target_qid}"' in html, "?q= 应传给前端定位"
    assert MARKER not in html
    user_dir_html = user.get("/interview/k8s").get_data(as_text=True)
    assert MARKER not in user_dir_html, "登录后的方向页初始 HTML 也不得包含答案"
    assert f'data-reveal="{target_qid}"' in user_dir_html
    assert 'data-answer hidden' in user_dir_html

    # 刷题页 noindex；robots.txt 屏蔽
    practice_resp = user.get("/interview/k8s/practice")
    assert "noindex" in practice_resp.headers.get("X-Robots-Tag", "") or \
        "noindex" in practice_resp.get_data(as_text=True)
    robots_txt = anon.get("/robots.txt").get_data(as_text=True)
    assert "Disallow: /interview/*/practice" in robots_txt

    # /cert/interview/* 不作为公开路由
    r = anon.get("/cert/interview")
    assert r.status_code == 301 and r.headers["Location"].endswith("/interview")
    r = anon.get("/cert/interview/k8s")
    assert r.status_code == 301 and r.headers["Location"].endswith("/interview/k8s")
    assert anon.get("/api/cert/interview/k8s/intro").status_code == 404
    print("4) 页面：/interview 六方向、方向页只列本方向、未登录 /practice 302 带 next、无答案泄露 ✅")

    # ------------------------------------------------------------------ 4) 接口安全：公开接口不含答案
    answer_keys = ("answer_md", "key_points", "follow_ups")
    for client, who in ((anon, "游客"), (user, "登录用户")):
        listing = client.get("/api/interview/questions?slug=k8s&page=1&page_size=20")
        assert listing.status_code == 200
        raw = listing.get_data(as_text=True)
        for key in answer_keys:
            assert key not in raw, f"{who} 题目列表响应不得出现 {key}"
        assert MARKER not in raw
        payload = listing.get_json()
        assert payload["total"] == 10 and len(payload["items"]) == 10
        item = payload["items"][0]
        assert set(item.keys()) >= {"id", "index", "question", "level", "tops", "rating", "next_review_at"}
        assert item["tops"] == ["排障", "调度"], item["tops"]
        assert set(item.keys()).isdisjoint(answer_keys)

        detail = client.get(f"/api/interview/questions/{target_qid}")
        assert detail.status_code == 200
        raw = detail.get_data(as_text=True)
        for key in answer_keys:
            assert key not in raw, f"{who} 单题响应不得出现 {key}"
        assert MARKER not in raw
        d = detail.get_json()
        assert d["id"] == target_qid and len(d["related"]) >= 1 and "answer_md" not in d

    # 未登录 reveal：401 + LOGIN_REQUIRED + login_url（保留原题），响应无答案
    r = anon.post(f"/api/interview/questions/{target_qid}/reveal")
    assert r.status_code == 401, r.status_code
    body = r.get_json()
    raw = r.get_data(as_text=True)
    assert body["ok"] is False and body["code"] == "LOGIN_REQUIRED" and body["reason"] == "LOGIN_REQUIRED"
    assert body["error"] == "登录后可查看参考答案"
    assert body["login_url"].startswith("/login?next="), body["login_url"]
    assert "%2Finterview%2Fk8s%2Fpractice%3Fq%3D" + str(target_qid) in body["login_url"], body["login_url"]
    for key in answer_keys:
        assert key not in raw
    assert MARKER not in raw

    # 站内 Referer 优先作为回跳来源
    r = anon.post(f"/api/interview/questions/{target_qid}/reveal", headers={
        "Referer": f"http://localhost/interview/k8s?q={target_qid}",
    })
    assert r.status_code == 401
    assert "%2Finterview%2Fk8s%3Fq%3D" + str(target_qid) in r.get_json()["login_url"], r.get_json()

    # 未登录 ratings / progress：401 + LOGIN_REQUIRED
    r = anon.post("/api/interview/ratings", json={"question_id": target_qid, "rating": 2})
    assert r.status_code == 401 and r.get_json()["code"] == "LOGIN_REQUIRED"
    assert r.get_json()["error"] == "请先登录后再自评"
    assert r.get_json()["login_url"].startswith("/login?next=")
    r = anon.get("/api/interview/progress?slug=k8s")
    assert r.status_code == 401 and r.get_json()["code"] == "LOGIN_REQUIRED"
    assert r.get_json()["error"] == "登录后查看学习进度"
    assert "%2Finterview%2Fk8s%2Fpractice" in r.get_json()["login_url"]

    # 未登录 directions：mastery / mastered / due 均为 0，题量真实
    dirs = anon.get("/api/interview/directions").get_json()["items"]
    assert len(dirs) == 6
    k8s_dir = next(d for d in dirs if d["slug"] == "k8s")
    assert k8s_dir["total"] == 10 and k8s_dir["mastered"] == 0
    assert k8s_dir["mastery"] == 0 and k8s_dir["due"] == 0 and k8s_dir["rated"] == 0
    assert k8s_dir["cert_path"] == "interview/k8s" and k8s_dir["tops"]
    print("5) 公开接口永不下发答案；未登录 reveal / ratings / progress 全部 401 + login_url ✅")

    # ------------------------------------------------------------------ 5) 登录后答案 + 自评校验
    r = user.post(f"/api/interview/questions/{target_qid}/reveal")
    assert r.status_code == 200
    data = r.get_json()
    assert MARKER in data["answer_md"] and "kubectl describe" in data["answer_md"]
    assert data["key_points"] == ["关键点 A1", "关键点 B1"]
    assert data["follow_ups"] == ["追问 1"]

    for bad_rating in (0, 4, "abc", None):
        r = user.post("/api/interview/ratings", json={"question_id": target_qid, "rating": bad_rating})
        assert r.status_code == 400, f"rating={bad_rating!r} 应被拒绝"
        assert r.get_json()["ok"] is False
    assert user.post("/api/interview/ratings", json={"rating": 1}).status_code == 400
    assert user.post("/api/interview/ratings", json={"question_id": 999999, "rating": 1}).status_code == 404
    assert user.post("/api/interview/questions/999999/reveal").status_code == 404

    # 自评 1：间隔 1 天；重复自评 rating_count 累加、只保留一行
    r = user.post("/api/interview/ratings", json={"question_id": target_qid, "rating": 1})
    assert r.status_code == 200
    d = r.get_json()
    assert d["question_id"] == target_qid and d["rating"] == 1
    assert approx_now_plus(d["next_review_at"], 1), f"rating=1 应 1 天后复习：{d['next_review_at']}"
    r2 = user.post("/api/interview/ratings", json={"question_id": target_qid, "rating": 1})
    assert r2.status_code == 200 and approx_now_plus(r2.get_json()["next_review_at"], 1)
    uid = models.get_user_by_username("user")["id"]
    assert ratings_count(uid, target_qid) == 1, "同一 (user_id, question_id) 只能保留一行"
    conn = models.get_conn()
    try:
        row = conn.execute(
            "SELECT rating, rating_count FROM interview_ratings WHERE user_id = ? AND question_id = ?",
            (uid, target_qid),
        ).fetchone()
    finally:
        conn.close()
    assert row["rating"] == 1 and row["rating_count"] == 2, f"rating_count 应累加到 2：{dict(row)}"

    # 自评 3：间隔 30 天
    r3 = user.post("/api/interview/ratings", json={"question_id": target_qid, "rating": 3})
    d3 = r3.get_json()
    assert r3.status_code == 200 and d3["rating"] == 3
    assert approx_now_plus(d3["next_review_at"], 30), f"rating=3 应 30 天后复习：{d3['next_review_at']}"
    print("6) 自评间隔 1 / 30 天、幂等 upsert（rating_count 累加、单行）、非法值 400 / 404 ✅")

    # ------------------------------------------------------------------ 6) 掌握度口径
    reset_ratings()
    ids = question_ids("k8s")
    assert len(ids) == 10
    for qid in ids[:3]:
        r = user.post("/api/interview/ratings", json={"question_id": qid, "rating": 3})
        assert r.status_code == 200
    prog = user.get("/api/interview/progress?slug=k8s").get_json()
    assert prog["total"] == 10 and prog["rated"] == 3 and prog["mastered"] == 3
    assert prog["vague"] == 0 and prog["failed"] == 0
    assert prog["mastery"] == 30.0, f"3/10 已掌握应为 30.0，实际 {prog['mastery']}"
    assert prog["due"] == 0, "30 天后才到期"
    # 自评 2 / 1 不计入已掌握
    user.post("/api/interview/ratings", json={"question_id": ids[3], "rating": 2})
    user.post("/api/interview/ratings", json={"question_id": ids[4], "rating": 1})
    prog = user.get("/api/interview/progress?slug=k8s").get_json()
    assert (prog["mastered"], prog["vague"], prog["failed"]) == (3, 1, 1)
    assert prog["mastery"] == 30.0, "掌握度分母始终为总题数 10"
    # directions 登录后返回真实掌握度
    mine = next(d for d in user.get("/api/interview/directions").get_json()["items"] if d["slug"] == "k8s")
    assert mine["mastery"] == 30.0 and mine["mastered"] == 3 and mine["rated"] == 5
    assert mine["total"] == 10
    print("7) 掌握度 = rating=3 题数 ÷ 方向总题数（3/10 = 30.0）✅")

    # ------------------------------------------------------------------ 7) 组卷排序与先洗牌后分页
    reset_ratings()
    past = (datetime.now() - timedelta(days=1)).strftime(TIME_FMT)
    future = (datetime.now() + timedelta(days=5)).strftime(TIME_FMT)
    conn = models.get_conn()
    try:
        def insert_rating(qid: int, rating: int, next_at: str) -> None:
            conn.execute(
                "INSERT INTO interview_ratings (user_id, question_id, bank_id, rating, "
                "rating_count, last_rated_at, next_review_at) VALUES (?, ?, ?, ?, 1, ?, ?)",
                (uid, qid, k8s_bank["id"], rating, past, next_at),
            )

        due_q, r1_q, r2_q, r3_q = ids[0], ids[1], ids[2], ids[3]
        insert_rating(due_q, 3, past)
        insert_rating(r1_q, 1, future)
        insert_rating(r2_q, 2, future)
        insert_rating(r3_q, 3, future)
        conn.commit()
    finally:
        conn.close()

    ordered = interview.list_questions("k8s", user_id=uid, page=1, page_size=20)["items"]
    order_ids = [it["id"] for it in ordered]
    assert order_ids[0] == due_q, f"到期复习题应排第一：{order_ids}"
    positions = {qid: i for i, qid in enumerate(order_ids)}
    assert positions[r1_q] < positions[r2_q] < positions[r3_q], "已自评题按 rating 升序（1→2→3）"
    for qid in ids[4:]:
        assert positions[qid] < positions[r1_q], "未自评题应排在已自评题之前"
    due_items = interview.list_questions("k8s", user_id=uid, filter_="due")["items"]
    assert [it["id"] for it in due_items] == [due_q], "filter=due 只返回到期题"
    unmastered = interview.list_questions("k8s", user_id=uid, filter_="unmastered", page_size=20)["items"]
    assert r3_q not in [it["id"] for it in unmastered], "filter=unmastered 排除已掌握题"
    assert r2_q in [it["id"] for it in unmastered] and r1_q in [it["id"] for it in unmastered]
    assert due_q not in [it["id"] for it in unmastered], "rating=3 的题即使到期也算已掌握"
    # progress.due 同步
    prog_due = user.get("/api/interview/progress?slug=k8s").get_json()
    assert prog_due["due"] == 1, f"due 应为 1，实际 {prog_due['due']}"

    reset_ratings()
    seen = set()
    for _ in range(15):
        page_items = interview.list_questions("k8s", user_id=uid, page=1, page_size=3)["items"]
        seen.update(it["id"] for it in page_items)
    assert len(seen) > 3, f"组卷应先洗牌再分页：15 次抽 3 题只覆盖 {len(seen)} 道"
    print("8) 组卷优先级：到期 → 未自评 → rating 升序；先洗牌后分页，15 次覆盖 > 单页题量 ✅")

    # ------------------------------------------------------------------ 8) admin 导入接口按 bank_mode 隔离
    linux_md = build_markdown(3, marker="LINUX_MARKER", direction="Linux 系统运维", prefix="Linux")
    r = admin.post("/api/admin/bank/import", json={
        "bank_mode": "interview", "slug": "linux", "markdown": linux_md,
        "filename": "linux面试题.md",
    })
    assert r.status_code == 200 and r.get_json()["ok"], r.get_json()
    data = r.get_json()["data"]
    assert data["bank_mode"] == "interview" and data["practice_bank"]["created"] is True
    assert data["practice_bank"]["inserted"] == 3 and data["practice_bank"]["failed"] == 0
    conn = models.get_conn()
    try:
        row = conn.execute(
            "SELECT * FROM question_banks WHERE cert_path = 'interview/linux' "
            "AND bank_mode = 'interview' ORDER BY id DESC LIMIT 1"
        ).fetchone()
        linux_bank = dict(row) if row else None
    finally:
        conn.close()
    assert linux_bank and linux_bank["bank_mode"] == "interview" and linux_bank["status"] == "published"
    linux_qs = question_ids("linux")
    assert len(linux_qs) == 3

    # 面试题导入到认证分类 / 认证题导入到面试方向 / 未选方向：全部拒绝
    interview_cat = bank.get_category_by_path("interview/k8s")
    exam_cat = bank.get_category_by_path("aliyun/acp/cloud")
    r = admin.post("/api/admin/bank/import", json={
        "bank_mode": "interview", "category_id": exam_cat["id"], "markdown": build_markdown(1),
    })
    assert r.status_code == 400 and "面试" in r.get_json()["error"], r.get_json()
    r = admin.post("/api/admin/bank/import", json={
        "bank_mode": "exam", "category_id": interview_cat["id"],
        "markdown": json.dumps({"questions": [{
            "type": "single", "question": "q", "options": {"A": "a", "B": "b"},
            "answer": "A", "explanation": "e",
        }]}, ensure_ascii=False),
        "fmt": "json",
    })
    assert r.status_code == 400 and "面试" in r.get_json()["error"], r.get_json()
    r = admin.post("/api/admin/bank/import", json={
        "bank_mode": "interview", "markdown": build_markdown(1),
    })
    assert r.status_code == 400, r.get_json()
    # 失败请求不应新增题库
    assert len(question_ids("linux")) == 3
    print("9) admin 导入接口：bank_mode=interview 按方向建库发布；类型错配 400 拒绝 ✅")

    # ------------------------------------------------------------------ 9) 删除题库级联删除自评
    lqid = linux_qs[0]
    r = user.post("/api/interview/ratings", json={"question_id": lqid, "rating": 2})
    assert r.status_code == 200
    assert ratings_count(uid, lqid) == 1
    practice_bank.delete_bank(linux_bank["id"])
    assert ratings_count(uid, lqid) == 0, "删除题库后 interview_ratings 应级联删除"
    assert interview.list_questions("linux")["total"] == 0
    assert anon.get("/interview/linux").status_code == 200  # 空库降级为「题库建设中」
    print("10) 删除面试题库后 interview_ratings 级联清零，空方向页面降级显示 ✅")

    # ------------------------------------------------------------------ 10) 认证页声明条 / 前置提示
    seed_exam_bank("linuxfoundation/kubernetes/ckad", "CKAD 模拟题库", "ckad-mock",
                   "CKAD：声明容器端口使用 Pod spec 中的哪个字段？")
    seed_exam_bank("redhat/rhel/rhca", "RHCA 模拟题库", "rhca-mock",
                   "RHCA：Ceph 中负责存储对象数据的守护进程是？")
    cka = anon.get("/cert/linuxfoundation/kubernetes/cka")
    assert cka.status_code == 200
    cka_html = cka.get_data(as_text=True)
    assert "真实考试为 100% 终端实操任务" in cka_html and "不能替代动手练习" in cka_html
    cks_html = anon.get("/cert/linuxfoundation/kubernetes/cks").get_data(as_text=True)
    assert "真实考试为 100% 终端实操任务" in cks_html
    assert "报考 CKS 需先持有有效期内的 CKA" in cks_html
    ckad_html = anon.get("/cert/linuxfoundation/kubernetes/ckad").get_data(as_text=True)
    assert "CKAD" in ckad_html and "题库建设中" not in ckad_html
    assert "CKAD 模拟题库" in ckad_html and "/practice/ckad-mock" in ckad_html, "CKAD 应有题库卡片且可开考"
    assert "报考 CKS" not in ckad_html, "CKAD 无前置要求，不应出现前置提示"
    rhcsa_html = anon.get("/cert/redhat/rhel/rhcsa").get_data(as_text=True)
    assert "红帽考试为纯实操，全程无选择题" in rhcsa_html
    rhce_html = anon.get("/cert/redhat/rhel/rhce").get_data(as_text=True)
    assert "红帽考试为纯实操" in rhce_html and "报考 RHCE 需先通过 RHCSA" in rhce_html
    rhca_html = anon.get("/cert/redhat/rhel/rhca").get_data(as_text=True)
    assert "RHCA" in rhca_html and "题库建设中" not in rhca_html
    assert "RHCA 模拟题库" in rhca_html and "/practice/rhca-mock" in rhca_html, "RHCA 应有题库卡片且可开考"
    assert "报考 RHCE" not in rhca_html, "RHCA 不插入前置提示"
    lf_dir = anon.get("/cert/linuxfoundation/kubernetes").get_data(as_text=True)
    assert "选择认证等级" in lf_dir and lf_dir.count("cert-card") >= 3
    assert all(name in lf_dir for name in ("CKA", "CKS", "CKAD"))
    rh_dir = anon.get("/cert/redhat/rhel").get_data(as_text=True)
    assert "选择认证等级" in rh_dir and all(name in rh_dir for name in ("RHCSA", "RHCE", "RHCA"))
    # 既有厂商页面不受影响
    assert "真实考试为 100% 终端实操任务" not in anon.get("/cert/aliyun/acp/cloud").get_data(as_text=True)
    print("11) 认证页：Linux 基金会 / 红帽声明条 + CKS / RHCE 前置提示；CKAD / RHCA 无占位 ✅")

    # ------------------------------------------------------------------ 11) SEO：sitemap 17 条新 URL
    sitemap = anon.get("/sitemap.xml").get_data(as_text=True)
    new_urls = [
        "/cert/linuxfoundation", "/cert/linuxfoundation/kubernetes",
        "/cert/linuxfoundation/kubernetes/cka", "/cert/linuxfoundation/kubernetes/cks",
        "/cert/linuxfoundation/kubernetes/ckad",
        "/cert/redhat", "/cert/redhat/rhel",
        "/cert/redhat/rhel/rhcsa", "/cert/redhat/rhel/rhce", "/cert/redhat/rhel/rhca",
        "/interview", "/interview/linux", "/interview/k8s", "/interview/cloud",
        "/interview/network", "/interview/devops", "/interview/db",
    ]
    assert len(new_urls) == 17
    for path in new_urls:
        assert f"<loc>http://localhost{path}</loc>" in sitemap, f"sitemap 缺少 {path}"
    assert "/practice" not in sitemap, "刷题页不在 sitemap"
    assert "/cert/interview" not in sitemap, "面试题库不出现在 /cert 命名空间"
    print("12) sitemap 新增 17 条 URL（认证 10 + 面试 7），不含 /practice 与 /cert/interview ✅")

    print("\n全部通过：面试题库导入、权限门槛、自评算法、级联与认证页差异化验证完成。")
finally:
    shutil.rmtree(_TMP_DIR, ignore_errors=True)
