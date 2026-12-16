"""老库兼容：没有 points_ledger 时，总榜按月榜记录聚合。"""
from __future__ import annotations

import sys
import tempfile
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import models  # noqa: E402

models.DB_PATH = Path(tempfile.mkdtemp(prefix="total-fallback-")) / "quiz.db"

import auth  # noqa: E402
import bank  # noqa: E402
import test_support  # noqa: E402
from app import app  # noqa: E402


def setup_module(_module=None):
    models.init_db()
    auth.create_default_users()
    auth.register_user("leader", "Leader12345")
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = models.get_conn()
    try:
        for username, points in (("leader", 7), ("user", 4)):
            uid = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()["id"]
            for period, key in (("month", "2026-12"), ("day", "2026-12-15")):
                conn.execute(
                    "INSERT INTO rankings (period_type, period_key, user_id, points, quiz_count, "
                    "best_score, updated_at) VALUES (?, ?, ?, ?, 1, ?, ?)",
                    (period, key, uid, points, points, now),
                )
        conn.commit()
    finally:
        conn.close()


def test_total_falls_back_to_month_rankings():
    rows = bank.top_ranking("total", 10)
    assert [row["points"] for row in rows] == [7, 4]

    client = app.test_client()
    test_support.login(client, "user", "user123")
    data = client.get("/api/ranking?period=total").get_json()["data"]
    assert data["me"]["rank"] == 2
    assert data["me"]["points"] == 4
    assert data["me"]["gap_to_prev"] == 3


if __name__ == "__main__":
    setup_module()
    test_total_falls_back_to_month_rankings()
    print("test_total_fallback: OK")
