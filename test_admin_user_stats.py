"""后台用户统计口径 + 最近登录时间回归。

覆盖两个修复点：
1. 用户统计与个人中心 v2.7 口径一致（quiz_records + 已交卷 bank_practice_sessions），
   不再恒为 0；
2. users 表新增 last_login_at，用户登录后记录最近登录时间，后台列表能展示。

全程使用独立临时 SQLite 库，不触碰 data/quiz.db；直接 `python test_admin_user_stats.py`。
"""
from __future__ import annotations

import os
import shutil
import tempfile
from datetime import datetime
import uuid
from pathlib import Path

os.environ.setdefault("DB_BACKEND", "sqlite")

import models  # noqa: E402

_TMP = Path(tempfile.mkdtemp(prefix="daily_quiz_admin_stats_"))
models.DB_PATH = _TMP / "quiz.db"

import auth  # noqa: E402
import db  # noqa: E402
import test_support  # noqa: E402
from app import app  # noqa: E402

ADMIN_API = "/api/admin/users"


def _cols(table: str) -> list[str]:
    conn = models.get_conn()
    try:
        return [r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()]
    finally:
        conn.close()


def _seed_refs() -> tuple[int, int]:
    """建一个认证分类与题库，拿到外键 id。"""
    conn = models.get_conn()
    try:
        conn.execute(
            "INSERT OR IGNORE INTO cert_categories "
            "(vendor_slug, vendor_name, direction_slug, direction_name, path_slug, "
            "cert_name, created_at) VALUES ('aliyun','阿里云','stat','统计测试',"
            "'aliyun/stat-test','统计测试认证','2026-12-18 00:00:00')"
        )
        conn.execute(
            "INSERT OR IGNORE INTO question_banks (slug, name, category_id, created_at) "
            "VALUES ('stat-bank','统计测试题库',"
            "(SELECT id FROM cert_categories WHERE path_slug='aliyun/stat-test'),"
            "'2026-12-18 00:00:00')"
        )
        conn.commit()
        cat_id = conn.execute(
            "SELECT id FROM cert_categories WHERE path_slug='aliyun/stat-test'"
        ).fetchone()[0]
        bank_id = conn.execute(
            "SELECT id FROM question_banks WHERE slug='stat-bank'"
        ).fetchone()[0]
        return int(cat_id), int(bank_id)
    finally:
        conn.close()


def _seed_quiz(user_id: int, cat_id: int, correct: int, total: int) -> None:
    conn = models.get_conn()
    try:
        conn.execute(
            "INSERT INTO quiz_records (user_id, category_id, cert_path, cert_name, "
            "question_ids, answers, total, correct, score, accuracy, duration, "
            "started_at, finished_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (user_id, cat_id, "aliyun/aca", "ACA", "[]", "[]", total, correct,
             float(correct), correct / total, 60,
             "2026-12-18 10:00:00", "2026-12-18 10:01:00"),
        )
        conn.commit()
    finally:
        conn.close()


def _seed_bank_session(user_id: int, bank_id: int, correct: int, total: int, status: str) -> None:
    conn = models.get_conn()
    try:
        conn.execute(
            "INSERT INTO bank_practice_sessions "
            "(token, bank_id, user_id, question_ids, answers, total, answered, correct, "
            "score, accuracy, status, started_at, created_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (f"tok-{uuid.uuid4().hex}", bank_id, user_id, "[]", "[]",
             total, total, correct, float(correct), correct / total, status,
             "2026-12-18 11:00:00", "2026-12-18 11:00:00"),
        )
        conn.commit()
    finally:
        conn.close()


def _seed_wrong(user_id: int) -> None:
    conn = models.get_conn()
    try:
        conn.execute(
            "INSERT OR IGNORE INTO daily_sets (date, title, total_sets, created_at) "
            "VALUES ('2026-12-18','统计测试套题',1,'2026-12-18 00:00:00')"
        )
        set_id = conn.execute(
            "SELECT id FROM daily_sets WHERE date='2026-12-18'"
        ).fetchone()[0]
        conn.execute(
            "INSERT OR IGNORE INTO questions (set_index, type, question, options, answer, "
            "daily_set_id, cert_category_id, created_at) "
            "VALUES (1,'single','统计测试题','{}','A',?,1,'2026-12-18 00:00:00')",
            (set_id,),
        )
        qid = conn.execute(
            "SELECT id FROM questions WHERE question='统计测试题'"
        ).fetchone()[0]
        conn.execute(
            "INSERT INTO wrong_questions (daily_set_id, question_id, user_id, "
            "user_answer, correct_answer, created_at) VALUES (?,?,?,?,?,?)",
            (set_id, qid, user_id, "A", "B", "2026-12-18 11:30:00"),
        )
        conn.commit()
    finally:
        conn.close()


def _clear_login(user_id: int) -> None:
    conn = models.get_conn()
    try:
        conn.execute("UPDATE users SET last_login_at = '' WHERE id = ?", (user_id,))
        conn.commit()
    finally:
        conn.close()


try:
    models.init_db()
    auth.create_default_users()
    app.config["TESTING"] = True

    # 0) 三套后端建表都带 last_login_at（这里跑 SQLite；MySQL 走 _migrate 补列）
    assert "last_login_at" in _cols("users"), "users 表缺少 last_login_at 字段"
    print("0) users 表含 last_login_at 字段  ✅")

    # 准备三个用户：user（有每日答题）、另一个（有已交卷练习）、第三个（无答题）
    u = models.get_user_by_username("user")
    uid_user = int(u["id"])
    created = auth.register_user("statuser", "stat123456")
    uid_stat = int(created["id"])
    created2 = auth.register_user("emptyuser", "empty123456")
    uid_empty = int(created2["id"])

    cat_id, bank_id = _seed_refs()

    # user：每日答题 4/10（40%）+ 1 道错题；另有 1 场未交卷练习（不应计入）
    _seed_quiz(uid_user, cat_id, correct=4, total=10)
    _seed_bank_session(uid_user, bank_id, correct=9, total=10, status="ongoing")
    _seed_wrong(uid_user)
    # statuser：2 场已交卷练习 8/10 与 2/10 => 合并 10/20（50%）；无每日答题
    _seed_bank_session(uid_stat, bank_id, correct=8, total=10, status="submitted")
    _seed_bank_session(uid_stat, bank_id, correct=2, total=10, status="submitted")
    # emptyuser：无答题

    stats = {r["username"]: r for r in models.list_users_with_stats()}

    # 1) 答题次数：quiz_records + submitted 场次；ongoing 不计入
    assert stats["user"]["record_count"] == 1, stats["user"]
    assert stats["statuser"]["record_count"] == 2, stats["statuser"]
    assert stats["emptyuser"]["record_count"] == 0, stats["emptyuser"]
    print("1) 答题次数按合并口径统计，未交卷场次不计入  ✅")

    # 2) 平均正确率按题加权（0~1 小数）
    assert abs(stats["user"]["avg_accuracy"] - 0.4) < 1e-6, stats["user"]
    assert abs(stats["statuser"]["avg_accuracy"] - 0.5) < 1e-6, stats["statuser"]
    assert stats["emptyuser"]["avg_accuracy"] is None, stats["emptyuser"]
    print("2) 平均正确率按题加权，无记录返回 None  ✅")

    # 3) 错题数取当前错题本条数
    assert stats["user"]["wrong_count"] == 1, stats["user"]
    print("3) 错题数取 wrong_questions 当前条数  ✅")

    # 4) 最近登录：touch_user_login 写入，列表能带出；空值走 '—'（前端处理）
    before = stats["user"]["last_login_at"]
    models.touch_user_login(uid_user)
    after = {r["username"]: r for r in models.list_users_with_stats()}["user"]["last_login_at"]
    assert after and after != before, (before, after)
    datetime.strptime(after, "%Y-%m-%d %H:%M:%S")
    assert stats["emptyuser"]["last_login_at"] in ("", None)
    print("4) touch_user_login 写入最近登录时间，列表可带出  ✅")

    # 5) 两个登录入口都会刷新最近登录时间（页面表单 /login + API /api/auth/login）
    _clear_login(uid_user)
    c = app.test_client()
    page = c.post("/login", data={
        "username": "user", "password": "user123", **test_support.captcha_fields("user"),
    })
    assert page.status_code == 302, page.status_code
    stamp = {r["username"]: r for r in models.list_users_with_stats()}["user"]["last_login_at"]
    assert stamp, "页面登录未更新 last_login_at"
    print("5) 页面登录入口刷新最近登录时间  ✅")

    _clear_login(uid_stat)
    capi = test_support.captcha_fields("user")
    api = c.post("/api/auth/login", json={
        "username": "statuser", "password": "stat123456",
        "captchaKey": capi["captcha_key"],
        "captchaCode": capi["captcha_code"],
    })
    assert api.status_code == 200 and api.get_json()["ok"], api.get_data(as_text=True)
    stamp2 = {r["username"]: r for r in models.list_users_with_stats()}["statuser"]["last_login_at"]
    assert stamp2, "API 登录未更新 last_login_at"
    print("6) API 登录入口刷新最近登录时间  ✅")

    # 7) 后台 API 返回新字段与正确统计；前端列定义包含"最近登录"
    with c.session_transaction() as sess:
        test_support.set_session(sess, models.get_admin_by_username("admin"), is_admin=True)
    resp = c.get(ADMIN_API)
    assert resp.status_code == 200 and resp.get_json()["ok"], resp.get_data(as_text=True)
    api_users = {r["username"]: r for r in resp.get_json()["data"]["users"]}
    assert api_users["statuser"]["record_count"] == 2
    assert abs(api_users["statuser"]["avg_accuracy"] - 0.5) < 1e-6
    assert api_users["statuser"]["last_login_at"]

    js = (Path(__file__).parent / "static" / "admin" / "admin.js").read_text(encoding="utf-8")
    assert "last_login_at: '最近登录'" in js, "前端未配置最近登录列"
    print("7) 后台 API 返回新字段，前端列含'最近登录'  ✅")

    print("\n✅ 后台用户统计与最近登录回归全部通过")
finally:
    shutil.rmtree(_TMP, ignore_errors=True)
