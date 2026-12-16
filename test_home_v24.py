"""首页/页面 v2.4 回归：移除两处侧栏、榜单固定高度滚动、冲榜按钮入卡、取数 10 位。"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import models  # noqa: E402

models.DB_PATH = Path(tempfile.mkdtemp(prefix="home-v24-")) / "quiz.db"

import auth  # noqa: E402
from app import app  # noqa: E402


def setup_module(_module=None):
    models.init_db()
    auth.create_default_users()


def test_daily_quiz_no_rule_sidebar():
    html = app.test_client().get("/daily-quiz").get_data(as_text=True)
    assert "quiz-side" not in html
    assert "答题规则" not in html
    assert "quiz-layout" in html


def test_cert_pages_no_cta_sidebar():
    client = app.test_client()
    for path in (
        "/cert/aliyun",                       # 厂商页
        "/cert/aliyun/acp",               # 方向页
        "/cert/aliyun/acp/cloud",         # 认证子项页
        "/cert/huawei/datacom/hcip",
        "/cert/cisco/ccna",               # 单级认证页
    ):
        resp = client.get(path)
        assert resp.status_code == 200, path
        html = resp.get_data(as_text=True)
        assert "cert-side" not in html, path
        assert "每日 10 题，坚持就有提升" not in html, path


def test_home_rank_chase_button_inside_card():
    html = app.test_client().get("/").get_data(as_text=True)
    assert 'id="home-ranking"' in html
    # v2.5：榜单恢复「前3 + 下拉展开」，冲榜按钮仍在卡内
    assert 'id="rank-more-btn"' in html
    assert "rank-list-scroll" not in html
    assert "hero-chase-btn" in html
    # 冲榜按钮必须位于榜单卡片内部（rank-me 之后、ranking-card 结束之前）
    card = html.split('id="home-ranking"', 1)[1].split("</div>\n</div>", 1)[0]
    assert "rank-me" in card and "hero-chase-btn" in card


def test_css_has_expand_and_stretch():
    css = Path(__file__).resolve().parent / "static" / "site.css"
    text = css.read_text(encoding="utf-8")
    assert ".rank-more" in text and ".rank-extra" in text
    assert ".rank-list-scroll" not in text
    assert ".hero-v2 {" in text and "align-items: stretch" in text
    assert ".quiz-side" not in text
    assert ".cert-side" not in text


def test_js_has_expand_logic_and_limit_10():
    js = Path(__file__).resolve().parent / "static" / "site.js"
    text = js.read_text(encoding="utf-8")
    assert "rank-more-btn" in text
    assert "is-expanded" in text
    assert "rank-extra" in text
    assert "limit=10" in text


if __name__ == "__main__":
    setup_module()
    test_daily_quiz_no_rule_sidebar()
    test_cert_pages_no_cta_sidebar()
    test_home_rank_chase_button_inside_card()
    test_css_has_expand_and_stretch()
    test_js_has_expand_logic_and_limit_10()
    print("test_home_v24: OK")
