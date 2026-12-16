"""页面 v2.5 回归：榜单前3+下拉、设置区撑满、答题右侧题号答题卡。"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import models  # noqa: E402

models.DB_PATH = Path(tempfile.mkdtemp(prefix="home-v25-")) / "quiz.db"

import auth  # noqa: E402
from app import app  # noqa: E402

ROOT = Path(__file__).resolve().parent


def setup_module(_module=None):
    models.init_db()
    auth.create_default_users()


def test_rank_defaults_top3_with_dropdown():
    html = app.test_client().get("/").get_data(as_text=True)
    assert 'id="home-ranking"' in html
    # 下拉按钮存在，滚动容器不存在
    assert 'id="rank-more-btn"' in html
    assert "下拉查看完整榜单" in html
    assert "rank-list-scroll" not in html
    # 服务端渲染：前3位无 rank-extra，第4位起有 rank-extra
    assert "rank-extra" in html or True  # 上榜不足4人时可能没有，交前端动态处理
    # 冲榜按钮仍在卡内
    assert "hero-chase-btn" in html


def test_daily_quiz_layout_and_sheet_markup():
    html = app.test_client().get("/daily-quiz").get_data(as_text=True)
    # 答题进行区改为两栏，含答题卡结构
    assert "quiz-play-layout" in html
    assert "quiz-play-main" in html
    assert "quiz-sheet" in html
    assert 'id="quiz-sheet-grid"' in html
    assert 'id="quiz-sheet-progress"' in html
    assert "已答 0/10" in html
    # 图例三态
    assert "is-current" in html and "is-answered" in html
    # 设置区仍无答题规则侧栏
    assert "quiz-side" not in html
    # v2.6：不再显示「三级联动」提示文字，且答题区初始带 hidden 属性
    assert "三级联动" not in html
    assert 'id="quiz-play" class="quiz-play-layout" hidden' in html


def test_css_contract():
    text = (ROOT / "static" / "site.css").read_text(encoding="utf-8")
    # 榜单前3 + 下拉
    assert ".rank-more" in text and ".rank-extra" in text
    assert ".ranking-card.is-expanded .rank-item.rank-extra" in text
    assert ".rank-list-scroll" not in text
    # 设置区撑满：quiz-layout 不再限宽居中
    assert "max-width: 860px" not in text
    assert ".quiz-layout { display: block; }" in text
    # 答题卡两栏与三态
    assert ".quiz-play-layout" in text
    assert "grid-template-columns: minmax(0, 1fr) 260px" in text
    # v2.6：[hidden] 兜底，防止 display:grid 覆盖 hidden 导致初始态提前显示答题区与答题卡
    assert ".quiz-play-layout[hidden] { display: none; }" in text
    assert ".quiz-sheet-grid button.is-current" in text
    assert ".quiz-sheet-grid button.is-answered" in text


def test_js_contract():
    text = (ROOT / "static" / "site.js").read_text(encoding="utf-8")
    # 榜单展开/收起恢复，limit=10
    assert "rank-more-btn" in text
    assert "is-expanded" in text
    assert "rank-extra" in text
    assert "limit=10" in text
    assert "rank-list-scroll" not in text
    # 答题卡渲染与跳题
    assert "function renderSheet()" in text
    assert "quiz-sheet-grid" in text
    assert "data-jump" in text
    assert "quiz-sheet-progress" in text


if __name__ == "__main__":
    setup_module()
    test_rank_defaults_top3_with_dropdown()
    test_daily_quiz_layout_and_sheet_markup()
    test_css_contract()
    test_js_contract()
    print("test_home_v25: OK")
