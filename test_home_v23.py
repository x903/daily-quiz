"""首页 v2.3 回归：广告 Banner 投放、同宽/独立列标记、榜单仅首页、上传校验。"""
from __future__ import annotations

import io
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import models  # noqa: E402

models.DB_PATH = Path(tempfile.mkdtemp(prefix="home-v23-")) / "quiz.db"

import auth  # noqa: E402
import home_banners  # noqa: E402
import test_support  # noqa: E402
from app import app  # noqa: E402


def setup_module(_module=None):
    models.init_db()
    auth.create_default_users()


def _clear_banners():
    conn = models.get_conn()
    try:
        conn.execute("DELETE FROM home_banners")
        conn.commit()
    finally:
        conn.close()
    home_banners.invalidate()


def _png_bytes() -> bytes:
    # 1x1 png
    return (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
            b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00"
            b"\x01\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82")


def test_migration_creates_home_banners_table():
    conn = models.get_conn()
    try:
        names = [row["name"] for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='home_banners'"
        ).fetchall()]
    finally:
        conn.close()
    assert "home_banners" in names
    models.init_db()  # 幂等


def test_slot_falls_back_to_quote_without_banner():
    _clear_banners()
    slot = home_banners.resolve_slot(force=True)
    assert slot["slot_type"] == "quote"
    assert slot["content"]
    assert slot["slogan"] == "一题一分，每天更进一步"
    assert "ad_title" not in slot


def test_admin_can_upload_banner_and_home_shows_ad():
    _clear_banners()
    client = app.test_client()
    test_support.login(client, "admin", "admin123")

    upload = client.post(
        "/api/admin/banners/upload",
        data={"image": (io.BytesIO(_png_bytes()), "banner.png")},
        content_type="multipart/form-data",
    )
    assert upload.status_code == 200, upload.get_data(as_text=True)
    image_url = upload.get_json()["data"]["image_url"]
    assert image_url.startswith("/static/uploads/banners/")
    # 上传的文件可通过静态路由访问
    assert client.get(image_url).status_code == 200

    created = client.post("/api/admin/banners", json={
        "name": "春招冲刺", "image_url": image_url, "title": "专项突破课程上线",
        "subtitle": "限时免费试听", "cta_text": "立即查看", "link_url": "/course/demo",
        "priority": 10, "status": "enabled",
    })
    assert created.status_code == 200, created.get_data(as_text=True)
    banner_id = created.get_json()["data"]["id"]

    slot = home_banners.resolve_slot(force=True)
    assert slot["slot_type"] == "ad"
    assert slot["banner_id"] == banner_id
    assert slot["title"] == "专项突破课程上线"

    html = client.get("/").get_data(as_text=True)
    assert image_url in html
    assert "专项突破课程上线" in html
    assert "顶部广告位" not in html
    # v2.5：榜单恢复「前3 + 下拉展开」，冲榜按钮仍在榜单卡内
    assert 'id="rank-more-btn"' in html
    assert "hero-chase-btn" in html

    return banner_id


def test_higher_priority_wins_and_toggle_back_to_quote():
    _clear_banners()
    client = app.test_client()
    test_support.login(client, "admin", "admin123")
    low = client.post("/api/admin/banners", json={
        "name": "低优先级", "image_url": "/static/uploads/banners/a.png",
        "status": "enabled", "priority": 1,
    }).get_json()["data"]["id"]
    high = client.post("/api/admin/banners", json={
        "name": "高优先级", "image_url": "/static/uploads/banners/b.png",
        "status": "enabled", "priority": 99,
    }).get_json()["data"]["id"]
    assert home_banners.resolve_slot(force=True)["banner_id"] == high

    # 停用高优先级后，回退到低优先级
    client.post(f"/api/admin/banners/{high}/toggle", json={"status": "disabled"})
    assert home_banners.resolve_slot(force=True)["banner_id"] == low
    # 全部停用后回退名言
    client.post(f"/api/admin/banners/{low}/toggle", json={"status": "disabled"})
    assert home_banners.resolve_slot(force=True)["slot_type"] == "quote"


def test_expired_banner_not_shown():
    _clear_banners()
    client = app.test_client()
    test_support.login(client, "admin", "admin123")
    past = (datetime.now() - timedelta(days=2)).strftime("%Y-%m-%d %H:%M:%S")
    bid = client.post("/api/admin/banners", json={
        "name": "已过期", "image_url": "/static/uploads/banners/c.png",
        "status": "enabled", "valid_to": past, "priority": 100,
    }).get_json()["data"]["id"]
    assert home_banners.resolve_slot(force=True)["slot_type"] == "quote"
    client.delete(f"/api/admin/banners/{bid}")


def test_upload_rejects_invalid_files():
    _clear_banners()
    client = app.test_client()
    test_support.login(client, "admin", "admin123")
    bad = client.post(
        "/api/admin/banners/upload",
        data={"image": (io.BytesIO(b"not an image"), "evil.txt")},
        content_type="multipart/form-data",
    )
    assert bad.status_code == 400
    assert bad.get_json()["code"] in ("IMAGE_TYPE", "IMAGE_CONTENT")

    too_big = client.post(
        "/api/admin/banners/upload",
        data={"image": (io.BytesIO(_png_bytes() + b"x" * (500 * 1024)), "big.png")},
        content_type="multipart/form-data",
    )
    assert too_big.status_code == 400
    assert too_big.get_json()["code"] == "IMAGE_TOO_LARGE"


def test_link_whitelist_and_time_validation():
    _clear_banners()
    client = app.test_client()
    test_support.login(client, "admin", "admin123")
    bad_link = client.post("/api/admin/banners", json={
        "name": "钓鱼链接", "image_url": "/static/uploads/banners/x.png",
        "link_url": "https://evil.example.com/steal", "status": "enabled",
    })
    assert bad_link.status_code == 400
    assert bad_link.get_json()["code"] == "LINK_HOST"

    bad_time = client.post("/api/admin/banners", json={
        "name": "时间错误", "image_url": "/static/uploads/banners/x.png",
        "valid_from": "2026-12-20 00:00:00", "valid_to": "2026-12-10 00:00:00",
    })
    assert bad_time.status_code == 400
    assert bad_time.get_json()["code"] == "TIME_RANGE"


def test_banner_api_requires_admin():
    client = app.test_client()
    assert client.get("/api/admin/banners").status_code == 401


def test_ranking_only_on_home_page():
    client = app.test_client()
    for path in ("/", "/daily-quiz", "/cert/huawei", "/interview"):
        resp = client.get(path)
        if resp.status_code != 200:
            continue
        html = resp.get_data(as_text=True)
        if path == "/":
            assert 'id="home-ranking"' in html
        else:
            assert 'id="home-ranking"' not in html
    assert client.get("/ranking").status_code == 302
    assert "/ranking" not in client.get("/sitemap.xml").get_data(as_text=True)


if __name__ == "__main__":
    setup_module()
    test_migration_creates_home_banners_table()
    test_slot_falls_back_to_quote_without_banner()
    test_admin_can_upload_banner_and_home_shows_ad()
    test_higher_priority_wins_and_toggle_back_to_quote()
    test_expired_banner_not_shown()
    test_upload_rejects_invalid_files()
    test_link_whitelist_and_time_validation()
    test_banner_api_requires_admin()
    test_ranking_only_on_home_page()
    print("test_home_v23: OK")
