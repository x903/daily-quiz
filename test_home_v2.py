"""首页 v2.2 回归：顶部广告位、每日名言、口号与总榜。"""
from __future__ import annotations

import sys
import tempfile
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import models  # noqa: E402

models.DB_PATH = Path(tempfile.mkdtemp(prefix="home-v2-")) / "quiz.db"

import auth  # noqa: E402
import bank  # noqa: E402
import daily_quote  # noqa: E402
import test_support  # noqa: E402
from app import app  # noqa: E402


def setup_module(_module=None):
    models.init_db()
    auth.create_default_users()
    auth.register_user("leader", "Leader12345")
    auth.register_user("third", "Third12345")

    today = date.today().isoformat()
    conn = models.get_conn()
    try:
        conn.execute(
            "INSERT INTO daily_sets (date, title, total_sets, status, created_at) "
            "VALUES (?, ?, 1, 'published', ?)",
            (today, "首页 v2 测试数据", "2026-12-15 00:00:00"),
        )
        daily_set_id = conn.execute("SELECT MAX(id) AS id FROM daily_sets").fetchone()["id"]
        rows = [
            ("user", 5, 5, 2), ("user", 3, 3, 2), ("user", 2, 2, 2),
            ("leader", 12, 12, 12), ("third", 4, 4, 4),
        ]
        for username, points, correct, total in rows:
            user = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
            conn.execute(
                "INSERT INTO points_ledger "
                "(user_id, daily_set_id, earned_date, set_date, points, correct, total, source, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, 'quiz', ?)",
                (user["id"], daily_set_id, today, today, points, correct, total,
                 "2026-12-15 09:00:00"),
            )
        conn.commit()
    finally:
        conn.close()


def test_daily_quote_is_stable_and_not_repeated():
    today = date(2026, 12, 15)
    tomorrow = date(2026, 12, 16)
    first = daily_quote.slot_payload(today)
    second = daily_quote.slot_payload(today)
    assert first == second
    assert first["slot_id"] == "home_top_slot"
    assert first["slot_type"] == "quote"
    assert first["content"] and first["attribution"]
    assert first["slogan"] == "一题一分，每天更进一步"
    assert daily_quote.slot_payload(tomorrow)["content"] != first["content"]


def test_home_page_contains_top_slot_slogan_and_total_tab():
    client = app.test_client()
    response = client.get("/")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    for marker in (
        "home_top_slot", "每日一句", "今日名言",
        "一题一分，每天更进一步", "排行榜 · 比一比", "总榜", "答题冲榜",
    ):
        assert marker in html, marker
    # v2.3：内部标签不得出现在前台
    assert "顶部广告位" not in html


def test_quote_and_home_apis_expose_slot_contract():
    client = app.test_client()
    quote = client.get("/api/quote/today")
    assert quote.status_code == 200
    data = quote.get_json()["data"]
    assert data["slot_type"] == "quote"
    assert "ad_url" not in data  # v2.3 统一契约不再暴露旧的 ad_* 空字段
    home = client.get("/api/home").get_json()["data"]
    assert home["top_slot"]["slot_id"] == "home_top_slot"
    assert home["slogan"] == "一题一分，每天更进一步"


def test_total_ranking_uses_points_ledger_and_returns_gap():
    client = app.test_client()
    rows = bank.top_ranking("total", 10)
    assert [row["points"] for row in rows[:3]] == [12, 10, 4]
    assert rows[0]["display_name"] == "leader"

    test_support.login(client, "user", "user123")
    response = client.get("/api/ranking?period=total&limit=10")
    assert response.status_code == 200
    data = response.get_json()["data"]
    assert data["period"] == "total"
    assert data["rows"][0]["points"] == 12
    assert data["me"]["rank"] == 2
    assert data["me"]["points"] == 10
    assert data["me"]["gap_to_prev"] == 2
    assert data["me"]["quiz_count"] == 3


def test_invalid_period_falls_back_to_day():
    client = app.test_client()
    data = client.get("/api/ranking?period=bad").get_json()["data"]
    assert data["period"] == "day"


def test_ranking_page_removed():
    """v2.3：排行榜仅首页展示，独立页 302 回首页。"""
    client = app.test_client()
    response = client.get("/ranking?period=total")
    assert response.status_code == 302
    assert "/#syl-rank" in response.headers.get("Location", "")
    sitemap = client.get("/sitemap.xml").get_data(as_text=True)
    assert "/ranking" not in sitemap


if __name__ == "__main__":
    setup_module()
    test_daily_quote_is_stable_and_not_repeated()
    test_home_page_contains_top_slot_slogan_and_total_tab()
    test_quote_and_home_apis_expose_slot_contract()
    test_total_ranking_uses_points_ledger_and_returns_gap()
    test_invalid_period_falls_back_to_day()
    test_ranking_page_removed()
    print("test_home_v2: OK")
