"""页面 v2.8 主题回归：蓝紫渐变视觉主题（PRD-UI-V28）。

覆盖：
1. `style.css` 新 Design Tokens（主色 / 渐变 / 浅底 / 描边 / 阴影）与首屏氛围背景
2. 顶栏方案 A（浅色毛玻璃 + 深色文字 + 渐变 Logo）与主/次按钮形态
3. 首页 Hero 渐变标题、榜单卡、每日一句、冲榜按钮
4. 答题页 / 模拟考 / 大纲练习的进度条、答题卡选中态、分数渐变数字
5. 语义色（对/错/警告/奖牌）保持不变；管理后台不跟随换肤
6. 旧主色 `#3b6ef5` 等已从前后台前台样式与脚本中清理
7. 页面渲染：theme-color、新主题下首页 / 每日答题 / 登录页仍正常且关键结构不变
"""
from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import models  # noqa: E402

models.DB_PATH = Path(tempfile.mkdtemp(prefix="theme-v28-")) / "quiz.db"

import auth  # noqa: E402
from app import app  # noqa: E402

ROOT = Path(__file__).resolve().parent
STYLE = (ROOT / "static" / "style.css").read_text(encoding="utf-8")
SITE = (ROOT / "static" / "site.css").read_text(encoding="utf-8")
PRACTICE = (ROOT / "static" / "practice.css").read_text(encoding="utf-8")
ACCOUNT = (ROOT / "static" / "account.css").read_text(encoding="utf-8")
INTERVIEW = (ROOT / "static" / "interview.css").read_text(encoding="utf-8")
FRONT_CSS = [STYLE, SITE, PRACTICE, ACCOUNT, INTERVIEW]
FRONT_JS = [
    (ROOT / "static" / "site.js").read_text(encoding="utf-8"),
    (ROOT / "static" / "recover.js").read_text(encoding="utf-8"),
]

OLD_PRIMARY_TOKENS = ["#3b6ef5", "#2f59c7", "#2f6bff", "#6a8bff", "#4f8bff"]


def setup_module(_module=None):
    models.init_db()
    auth.create_default_users()


# ---------------------------------------------------------------------------
# 1. Design Tokens
# ---------------------------------------------------------------------------
def test_design_tokens():
    for token in (
        "--bg: #f6f7fc",
        "--primary: #4d63f6",
        "--primary-d: #3a4be0",
        "--primary-2: #8b5cf6",
        "--brand-soft: #eef1ff",
        "--brand-soft-2: #f3efff",
        "--brand-line: #dde2ff",
        "--brand-line-strong: #c4ccfb",
        "--grad-brand: linear-gradient(96deg, #2f8bfd 0%, #4d6bfa 45%, #8b5cf6 100%)",
        "--grad-title: linear-gradient(92deg, #3f6df8 0%, #6d5cf6 55%, #9b6bf5 100%)",
        "--grad-soft: linear-gradient(135deg, #f2f6ff 0%, #f6f2ff 100%)",
        "--grad-avatar: linear-gradient(135deg, #4d6bfa 0%, #8b5cf6 100%)",
        "--shadow-brand",
        "--ok: #1f9d55",
        "--bad: #e2483a",
    ):
        assert token in STYLE, f"style.css 缺少 {token}"


def test_global_ambient_background():
    assert "radial-gradient(720px 380px at 16% -8%" in STYLE
    assert "radial-gradient(660px 380px at 86% -12%" in STYLE
    assert "rgba(77, 107, 250, .17)" in STYLE and "rgba(139, 92, 246, .15)" in STYLE
    # 光晕只在首屏出现在 body 背景，不引入位图
    assert "background-image: url(" not in STYLE and "url(http" not in STYLE


# ---------------------------------------------------------------------------
# 2. 顶栏（方案 A）与按钮
# ---------------------------------------------------------------------------
def test_topbar_light_glass():
    block = re.search(r"\.topbar\s*\{([^}]*)\}", STYLE)
    assert block, "缺少 .topbar 规则"
    body = block.group(1)
    assert "rgba(255, 255, 255, .82)" in body
    assert "backdrop-filter" in body
    assert "color: var(--ink)" in body
    assert "linear-gradient" not in body, "顶栏不应再使用深色渐变条（方案 A）"
    assert ".nav .nav-login" in STYLE and ".nav .nav-register" in STYLE
    assert ".nav .nav-register { color: #fff; background: var(--grad-brand)" in STYLE
    assert ".nav > a.is-current { color: var(--primary)" in SITE
    assert "background: var(--grad-brand); border: 0;" in SITE
    # 深色顶栏时代的白色导航文字已清理
    assert ".nav a { color: #edf0ff" not in STYLE
    assert ".nav-user b { color: #fff; }" not in STYLE
    assert ".nav-logout { color: #d9dcff" not in STYLE


def test_buttons_gradient_and_ghost():
    assert "background: var(--grad-brand); color: #fff; border: none;" in STYLE
    assert "box-shadow: var(--shadow-brand);" in STYLE
    assert ".btn:hover { background: var(--grad-brand-hover); }" in STYLE
    assert ".btn-ghost { background: #fff; color: var(--ink); border: 1px solid var(--brand-line); box-shadow: none; }" in STYLE
    assert ".btn-ghost:hover { background: var(--brand-soft); border-color: var(--brand-line-strong); color: var(--primary); }" in STYLE
    assert ".btn-primary { background: var(--grad-brand);" in STYLE
    # 后台不继承渐变阴影
    assert "body.admin-shell .btn, body.login-body .btn { box-shadow: none; }" in STYLE


# ---------------------------------------------------------------------------
# 3. 首页 Hero / 每日一句 / 榜单
# ---------------------------------------------------------------------------
def test_home_hero_gradient():
    assert ".hero-copy {\n    background: var(--grad-soft);" in SITE
    assert "font-weight: 800; color: var(--primary-d);\n    background: var(--grad-title);" in SITE
    assert "-webkit-background-clip: text; background-clip: text;" in SITE
    assert "@supports ((-webkit-background-clip: text) or (background-clip: text))" in SITE
    assert "-webkit-text-fill-color: transparent" in SITE
    # Hero 关键大数字同样渐变
    assert ".hero-stat b {\n    font-size: 26px; color: var(--primary-d); line-height: 1.2; font-weight: 800;\n    background: var(--grad-title);" in SITE
    # 布局契约（v2.3 / v2.5）不被主题改造破坏
    assert ".hero-v2 {" in SITE and "align-items: stretch" in SITE


def test_home_top_slot_and_ranking():
    assert "background: #fff; border: 1px solid var(--brand-line); box-shadow: var(--shadow);" in SITE
    assert ".top-slot-ad-cta {\n    flex: none; font-size: 12.5px; color: #fff; background: var(--grad-brand);" in SITE
    assert ".top-slot-quote-mark { font-size: 26px; line-height: 1; color: var(--primary-2); }" in SITE
    assert ".rank-head h3::before { content: \"\"; width: 4px; height: 15px; border-radius: 2px; background: var(--grad-brand); flex: none; }" in SITE
    assert "background: var(--grad-soft); border: 1px solid var(--brand-line);" in SITE
    assert ".hero-chase-btn {\n    display: block; text-align: center; padding: 11px 14px; border-radius: 12px;\n    background: var(--grad-brand);" in SITE
    assert ".hero-chase-btn:hover { background: var(--grad-brand-hover);" in SITE
    # 前 3 + 下拉与冲榜按钮逻辑保留
    assert ".rank-more" in SITE and ".rank-extra" in SITE
    assert "hero-chase-btn" in (ROOT / "templates" / "_ranking_card.html").read_text(encoding="utf-8")


def test_cards_and_profile_theme():
    assert ".vendor-card:hover { transform: translateY(-2px); box-shadow: 0 0 0 1px var(--brand-line-strong)" in SITE
    assert ".interview-entry {" in SITE and "background: var(--grad-soft); border: 1px solid var(--brand-line);" in SITE
    assert ".profile-hero {" in SITE and "background: var(--grad-soft);\n    border: 1px solid var(--brand-line);" in SITE
    assert "background: var(--grad-avatar);" in SITE
    assert ".my-rank-card {\n    display: flex; align-items: center; gap: 16px; background: var(--grad-soft);" in SITE
    assert ".cert-hero {\n    background: var(--grad-soft);" in SITE
    assert ".cert-hero-leaf { background: var(--grad-soft); }" in SITE


# ---------------------------------------------------------------------------
# 4. 答题页 / 模拟考 / 大纲 / 个人中心
# ---------------------------------------------------------------------------
def test_quiz_and_practice_theme():
    assert ".quiz-progress-bar { height: 100%; width: 0; background: var(--grad-brand);" in SITE
    assert ".quiz-sheet-grid button.is-current { background: var(--grad-brand); border-color: transparent;" in SITE
    assert ".quiz-sheet-legend i.is-current { background: var(--grad-brand); border-color: transparent; }" in SITE
    assert "background: conic-gradient(var(--primary) var(--p, 0%), #f1f3f9 0);" in SITE
    assert ".score-value {\n    position: relative; font-size: 36px; font-weight: 700; color: var(--primary-d);\n    background: var(--grad-title);" in SITE

    # 模拟考 / 大纲练习
    assert PRACTICE.count("background: var(--grad-brand)") >= 4, "practice.css 进度条/当前题应使用品牌渐变"
    assert ".bank-enter {\n    display: inline-flex; align-items: center; justify-content: center; flex: 0 0 auto;\n    padding: 8px 16px; border-radius: 8px; background: var(--grad-brand);" in PRACTICE
    assert ".bank-option.is-selected { border-color: var(--primary); background: var(--brand-soft);" in PRACTICE
    assert "linear-gradient(120deg, #1f2a5e 0%, #3b47c9 52%, #7c3ff0 100%)" in PRACTICE
    # 答题页两栏宽度契约（v1.2 / 大纲修复）不被破坏
    assert ".syl-layout { display: grid; grid-template-columns: 232px minmax(0, 1fr);" in PRACTICE
    assert "grid-template-columns: 232px minmax(0, 1fr) 300px" not in PRACTICE
    # 显隐兜底保留（v2.6）
    assert ".quiz-play-layout[hidden] { display: none; }" in SITE
    assert ".bank-exam [hidden] { display: none !important; }" in PRACTICE
    # 个人中心记录类型：每日答题改淡紫蓝，练习/大纲保留原有绿/黄区分
    assert ".kind-daily { background: var(--brand-soft); color: var(--primary-d); }" in ACCOUNT
    assert ".kind-practice { background: #eaf7f0; color: #1f7a4d; }" in ACCOUNT
    assert ".kind-syllabus { background: #fff3e3; color: #9a5b0a; }" in ACCOUNT
    # 面试题库
    assert ".iv-hero {\n    background: var(--grad-soft);" in INTERVIEW
    assert ".iv-reveal-btn { background: var(--grad-brand);" in INTERVIEW


def test_semantic_colors_unchanged():
    # 语义色（正确/错误/警告/奖牌）不得被主题化覆盖
    assert "--ok: #1f9d55;" in STYLE and "--bad: #e2483a;" in STYLE
    assert ".flash-success, .flash-ok { background: #e7f7ee; color: #1f7a45;" in STYLE
    assert ".flash-error { background: #fdeceb; color: #b23226;" in STYLE
    assert ".rank-1 .rank-no { background: #ffd76e; color: #7a4b00; }" in SITE
    assert ".rank-2 .rank-no { background: #dfe6ef; color: #46536a; }" in SITE
    assert ".rank-3 .rank-no { background: #f3d3b8; color: #8a4b1e; }" in SITE
    assert ".badge-card.earned { background: linear-gradient(160deg, #fffdf5, #fff7e0);" in SITE


# ---------------------------------------------------------------------------
# 5. 旧色清理 / 后台隔离 / 品牌资产
# ---------------------------------------------------------------------------
def test_old_primary_cleaned_from_frontend():
    for i, css in enumerate(FRONT_CSS):
        for old in OLD_PRIMARY_TOKENS:
            assert old not in css.lower(), f"前台 CSS #{i} 仍残留旧主色 {old}"
    for js in FRONT_JS:
        assert "#3b6ef5" not in js.lower() and "#2f59c7" not in js.lower()
        assert "#4d63f6" in js, "图表 / 密码强度已切换为新主色"


def test_admin_untouched():
    admin_css = (ROOT / "static" / "admin" / "admin.css").read_text(encoding="utf-8")
    assert "--a-primary: #2f6bff;" in admin_css, "管理后台保持自身主色体系，不跟随前台换肤"
    assert "--a-primary-dark: #1f4fd0;" in admin_css
    admin_js = (ROOT / "static" / "admin" / "admin.js").read_text(encoding="utf-8")
    assert "#3b6ef5" not in admin_js.lower()


def test_brand_assets():
    base = (ROOT / "templates" / "base.html").read_text(encoding="utf-8")
    assert '<meta name="theme-color" content="#4d63f6">' in base
    assert '#2f6bff' not in base
    favicon = (ROOT / "static" / "favicon.svg").read_text(encoding="utf-8")
    assert "#2f8bfd" in favicon and "#6d5cf6" in favicon and "#8b5cf6" in favicon
    assert "#3b6ef5" not in favicon


# ---------------------------------------------------------------------------
# 6. 页面渲染回归（结构与内容不变）
# ---------------------------------------------------------------------------
def test_pages_render_with_new_theme():
    client = app.test_client()

    home = client.get("/")
    assert home.status_code == 200
    html = home.get_data(as_text=True)
    assert '<meta name="theme-color" content="#4d63f6">' in html
    assert 'id="home-ranking"' in html and 'id="rank-more-btn"' in html
    assert "hero-chase-btn" in html
    assert 'id="quiz-play"' not in html  # 首页不含答题区
    assert "顶部广告位" not in html

    quiz = client.get("/daily-quiz")
    assert quiz.status_code == 200
    qhtml = quiz.get_data(as_text=True)
    assert 'id="quiz-play" class="quiz-play-layout" hidden' in qhtml
    assert "quiz-sheet-grid" in qhtml and "三级联动" not in qhtml

    login = client.get("/login")
    assert login.status_code == 200
    lhtml = login.get_data(as_text=True)
    assert 'name="theme-color" content="#4d63f6"' in lhtml
    assert 'class="auth-card"' in lhtml


if __name__ == "__main__":
    setup_module()
    funcs = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in funcs:
        fn()
        print(f"OK  {fn.__name__}")
    print(f"test_theme_v28: {len(funcs)} groups passed")
