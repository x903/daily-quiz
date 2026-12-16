"""认证题库网 · 用户端页面与 JSON API。

页面（全部服务端渲染，利于 SEO）：
    /                       首页：顶部广告位、首屏排行榜、认证分类
    /cert/<vendor>          厂商频道
    /cert/<vendor>/<dir>    方向频道；单级方向直接渲染认证详情
    /cert/<vendor>/<dir>/<level>  认证详情（介绍 + 题库 + 每日答题入口）
    /daily-quiz             每日答题（选认证 → 10 题 → 得分与错题解析）
    /profile                个人中心：账号 + 荣誉档案 + 排名 + 历史记录（需登录）
    /honors                 旧地址，301 到 /profile

接口：
    GET  /api/cert/tree
    GET  /api/cert/<path>/intro
    POST /api/quiz/start
    POST /api/quiz/submit
    GET  /api/ranking
    GET  /api/home-top-slot
    GET  /api/quote/today       兼容旧调用方
    GET  /api/profile/me
"""
from __future__ import annotations

from datetime import date
from urllib.parse import quote

from flask import (Blueprint, jsonify, redirect, render_template, request,
                   url_for)

import account
import bank
import catalog
import daily_quote
import home_banners
import interview
import practice_bank
import quiz_service
import security
import seo as seo_util
import syllabus

site = Blueprint("site", __name__)

# DiceBear 默认头像：用 username 作 seed，同一账号永远得到同一张图，且不同账号不同
AVATAR_STYLE = "initials"
AVATAR_BACKGROUNDS = "2f6bff,4f8bff,7aa5ff,5b8def,3d7bfd"


def dicebear_avatar(seed: str, size: int = 96) -> str:
    """生成稳定的默认头像地址；前端加载失败时回退到昵称首字母。"""
    value = quote(str(seed or "guest"), safe="")
    return (
        f"https://api.dicebear.com/9.x/{AVATAR_STYLE}/svg"
        f"?seed={value}&size={size}"
        f"&backgroundColor={AVATAR_BACKGROUNDS}"
        f"&backgroundType=gradientLinear&fontWeight=700&radius=50&scale=92"
    )


# ---------------------------------------------------------------------------
# 公共辅助
# ---------------------------------------------------------------------------

TYPE_LABELS = {"single": "单选题", "multiple": "多选题", "judge": "判断题"}
POOL_LABELS = {"category": "本认证题库", "direction": "同方向题库",
               "vendor": "同厂商题库", "global": "全站题库"}


def _json_error(message: str, status: int = 400):
    return jsonify({"ok": False, "error": message}), status


def _tree_with_counts() -> list[dict]:
    counts = bank.counts_by_path()
    tree = catalog.nav_tree()
    for vendor in tree:
        vendor_total = 0
        for direction in vendor["directions"]:
            direction_total = 0
            for leaf in direction["children"]:
                leaf["count"] = counts.get(leaf["path"], 0)
                direction_total += leaf["count"]
            if direction["single"]:
                # 单级方向的 children 为空，题量直接取它自己
                leaf_path = f"{vendor['slug']}/{direction['slug']}"
                direction_total = counts.get(leaf_path, 0)
                direction["count"] = direction_total
            direction["question_count"] = direction_total
            vendor_total += direction_total
        vendor["question_count"] = vendor_total
    return tree


def _platform_stats() -> dict:
    """首页顶部的平台统计。

    口径说明（均只统计 active 数据）：
    - categories：有可练习内容的认证方向数。只有「每日答题」或「模拟题库」任一里有题的
      active 分类才算，避免把 30 个空方向也算进来虚高数字。
    - questions：全站可练习题目，口径与每日答题抽题源一致：分类有已发布模拟题库时
      按模拟题库计数，否则回退旧题库。后台导入双写不会重复计数，重复导入也不会膨胀，
      并与首页认证树完全一致。
    - quizzes：累计答题次数 = 每日答题成绩 + 模拟答题场次。只数 quiz_records 会漏掉
      用户在模拟题库里的练习。
    """
    questions = int(sum(bank.counts_by_path().values()))
    conn = bank._conn()
    try:
        # 面试方向（path 以 interview/ 开头）不是认证，题库量单独在 /interview 统计
        categories = conn.execute(
            "SELECT COUNT(*) AS c FROM cert_categories c WHERE c.status='active' "
            "AND c.path_slug NOT LIKE 'interview/%' AND ("
            "  (SELECT COUNT(*) FROM questions q WHERE q.cert_category_id=c.id AND q.status='active')>0"
            "  OR (SELECT COUNT(*) FROM bank_questions bq JOIN question_banks b ON bq.bank_id=b.id "
            "      WHERE b.cert_path=c.path_slug AND bq.status='active' AND b.status='published' "
            "      AND b.bank_mode='exam')>0"
            ")"
        ).fetchone()["c"]
        quizzes = int(conn.execute("SELECT COUNT(*) AS c FROM quiz_records").fetchone()["c"]) \
            + int(conn.execute("SELECT COUNT(*) AS c FROM bank_practice_sessions").fetchone()["c"])
        users = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
        today_users = conn.execute(
            "SELECT COUNT(DISTINCT user_id) AS c FROM points_ledger WHERE earned_date = ?",
            (date.today().isoformat(),),
        ).fetchone()["c"]
        return {
            "questions": int(questions),
            "quizzes": int(quizzes),
            "users": int(users),
            "categories": int(categories),
            "today_users": int(today_users),
        }
    finally:
        conn.close()


def _period() -> str:
    period = (request.args.get("period") or "day").strip()
    # month 保留为历史链接兼容；首页与排行榜页默认展示日/周/总。
    return period if period in ("day", "week", "total", "month") else "day"


def _ranking_block(period: str | None = None, limit: int = 8) -> dict:
    period = period or _period()
    user = security.resolve_current_user()
    data = bank.ranking_payload(period, limit, user["id"] if user else None)
    data["labels"] = {"day": "日榜", "week": "周榜", "total": "总榜", "month": "月榜"}
    return data


def _related_leaves(leaf: dict, limit: int = 4) -> list[dict]:
    counts = bank.counts_by_path()
    same = [x for x in catalog.all_leaves()
            if x["vendor_slug"] == leaf["vendor_slug"] and x["path"] != leaf["path"]]
    same.sort(key=lambda x: (x["direction_slug"] != leaf["direction_slug"], x["path"]))
    for item in same:
        item["count"] = counts.get(item["path"], 0)
    return same[:limit]


# ---------------------------------------------------------------------------
# 首页
# ---------------------------------------------------------------------------

def render_home():
    tree = _tree_with_counts()
    stats = _platform_stats()
    ranking = _ranking_block(_period(), 10)
    meta = catalog.home_seo()
    seo = seo_util.page(
        meta["title"], meta["description"], "/",
        keywords=meta["keywords"],
        jsonld=seo_util.website_graph(meta["description"]),
    )
    # 累计答题属于登录后功能，游客页不展示该统计
    logged_in = bool(security.resolve_current_user())
    return render_template(
        "home.html",
        seo=seo,
        tree=tree,
        stats=stats,
        ranking=ranking,
        top_slot=home_banners.resolve_slot(),
        slogan=daily_quote.SITE_SLOGAN,
        today=date.today().isoformat(),
        logged_in=logged_in,
    )


@site.route("/api/home")
def api_home():
    return jsonify({"ok": True, "data": {
        "tree": _tree_with_counts(),
        "stats": _platform_stats(),
        "ranking": _ranking_block(_period(), 10),
        "top_slot": home_banners.resolve_slot(),
        "slogan": daily_quote.SITE_SLOGAN,
    }})


@site.route("/api/home-top-slot")
def api_home_top_slot():
    return jsonify({"ok": True, "data": home_banners.resolve_slot()})


@site.route("/api/quote/today")
def api_quote_today():
    """兼容旧调用方：仍返回统一 slot 契约（可能含广告）。"""
    return jsonify({"ok": True, "data": home_banners.resolve_slot()})


# ---------------------------------------------------------------------------
# 认证频道 / 认证详情
# ---------------------------------------------------------------------------

@site.route("/cert/<vendor_slug>")
def vendor_page(vendor_slug: str):
    vendor = catalog.get_vendor(vendor_slug)
    if not vendor:
        return render_template("404.html", seo={"title": "页面不存在 - 认证题库网"}), 404
    if vendor.get("kind") == "quiz":
        # 面试题库走独立前缀 /interview，不占用 /cert 命名空间
        return redirect("/interview", code=301)
    tree = next(v for v in _tree_with_counts() if v["slug"] == vendor_slug)
    leaves = catalog.vendor_leaves(vendor_slug)
    counts = bank.counts_by_path()
    total = sum(counts.get(l["path"], 0) for l in leaves)
    meta = catalog.vendor_seo(vendor)
    crumbs = [{"label": "首页", "url": "/"}, {"label": vendor["name"], "url": f"/cert/{vendor_slug}"}]
    seo = seo_util.page(
        meta["title"], meta["description"], meta["canonical"],
        keywords=meta["keywords"],
        jsonld=seo_util.graph(
            seo_util.breadcrumb_node(crumbs),
            seo_util.collection_node(
                f"{vendor['name']}认证题库", meta["description"], meta["canonical"],
            ),
        ),
    )
    return render_template(
        "cert.html",
        seo=seo,
        mode="vendor",
        vendor=tree,
        directions=tree["directions"],
        leaves=leaves,
        total_questions=total,
        ranking=_ranking_block("day", 5),
        crumbs=crumbs,
    )


@site.route("/cert/<vendor_slug>/<direction_slug>")
def direction_page(vendor_slug: str, direction_slug: str):
    vendor = catalog.get_vendor(vendor_slug)
    direction = catalog.get_direction(vendor_slug, direction_slug)
    if not vendor or not direction:
        return render_template("404.html", seo={"title": "页面不存在 - 认证题库网"}), 404
    if vendor.get("kind") == "quiz":
        return redirect(f"/interview/{direction_slug}", code=301)
    if catalog.is_single_level(vendor_slug, direction_slug):
        # 单级方向本身就是认证详情页
        return render_leaf(f"{vendor_slug}/{direction_slug}")
    tree = next(v for v in _tree_with_counts() if v["slug"] == vendor_slug)
    direction_view = next(d for d in tree["directions"] if d["slug"] == direction_slug)
    meta = catalog.direction_seo(vendor, direction)
    crumbs = catalog.breadcrumbs_for_path(f"{vendor_slug}/{direction_slug}")
    seo = seo_util.page(
        meta["title"], meta["description"], meta["canonical"],
        keywords=meta["keywords"],
        jsonld=seo_util.graph(
            seo_util.breadcrumb_node(crumbs),
            seo_util.collection_node(
                f"{vendor['name']}{direction['name']}题库",
                meta["description"], meta["canonical"],
            ),
        ),
    )
    return render_template(
        "cert.html",
        seo=seo,
        mode="direction",
        vendor=tree,
        direction=direction_view,
        leaves=[l for l in catalog.direction_leaves(vendor_slug, direction_slug)],
        total_questions=direction_view["question_count"],
        ranking=_ranking_block("day", 5),
        crumbs=crumbs,
    )


@site.route("/cert/<vendor_slug>/<direction_slug>/<level_slug>")
def leaf_page(vendor_slug: str, direction_slug: str, level_slug: str):
    # 单级认证的大纲 / 练习页与三级路由同形：/cert/<vendor>/<direction>/syllabus
    if level_slug in ("syllabus", "practice"):
        path = f"{vendor_slug}/{direction_slug}"
        if catalog.get_leaf(path):
            if level_slug == "syllabus":
                return render_syllabus(path)
            return render_syllabus_practice(path)
    return render_leaf(f"{vendor_slug}/{direction_slug}/{level_slug}")


@site.route("/cert/<vendor_slug>/<direction_slug>/<level_slug>/syllabus")
def syllabus_page(vendor_slug: str, direction_slug: str, level_slug: str):
    return render_syllabus(f"{vendor_slug}/{direction_slug}/{level_slug}")


@site.route("/cert/<vendor_slug>/<direction_slug>/<level_slug>/practice")
def syllabus_practice_page(vendor_slug: str, direction_slug: str, level_slug: str):
    return render_syllabus_practice(f"{vendor_slug}/{direction_slug}/{level_slug}")


def render_syllabus(path: str, version: str | None = None):
    """考试大纲详情页（服务端渲染，SEO 首屏）：支持 ?v= 版本切换。"""
    leaf = catalog.get_leaf(path)
    if not leaf or leaf.get("kind") == "quiz":
        return render_template("404.html", seo={"title": "页面不存在 - 认证题库网"}), 404
    version = (version if version is not None else request.args.get("v") or "").strip() or None
    try:
        data = syllabus.public_syllabus(path, version=version)
        version_list = syllabus.versions(path)
    except syllabus.SyllabusError as exc:
        title = "认证考试大纲暂未发布 - 认证题库网"
        return render_template(
            "404.html",
            seo=seo_util.page(title, exc.message, f"/cert/{path}/syllabus", robots="noindex,follow"),
        ), 404
    cert = data["cert"]
    syl = data["syllabus"]
    domains = data["domains"]
    stats = data["stats"]
    is_current = bool(data["is_current"])
    canonical = f"/cert/{path}/syllabus"
    title = f"{cert['cert_name']}考试大纲（{syl['exam_code']} {syl['version']}）- 认证题库网"
    description = (
        f"{cert['cert_name']}考试大纲（考试代码 {syl['exam_code']}，大纲版本 {syl['version']}）："
        f"{len(domains)} 个知识域、{stats['node_total']} 个知识点，站内配额 {syl['total_questions']} 题，"
        f"考试时长 {syl['duration_minutes']} 分钟，{syl['single_count']} 单选 + {syl['multiple_count']} 多选。"
    )
    crumbs = catalog.breadcrumbs_for_path(path) + [{"label": "考试大纲", "url": canonical}]
    seo = seo_util.page(
        title, description, canonical,
        keywords=f"{cert['cert_name']},考试大纲,{syl['exam_code']},{syl['version']},知识域,权重",
        jsonld=seo_util.graph(
            seo_util.breadcrumb_node(crumbs),
            seo_util.learning_resource_node(
                f"{cert['cert_name']}考试大纲（{syl['version']}）", description, canonical,
                level=syl["version"], questions=syl["total_questions"],
                vendor=cert["vendor_name"],
            ),
        ),
    )
    return render_template(
        "syllabus.html",
        seo=seo,
        leaf=leaf,
        cert=cert,
        syllabus=syl,
        domains=domains,
        stats=stats,
        versions=version_list,
        is_current=is_current,
        current_version=next((v["version"] for v in version_list if v.get("is_current")), ""),
        crumbs=crumbs,
        ranking=_ranking_block("day", 5),
        cert_url=f"/cert/{path}",
        syllabus_url=canonical,
        practice_url=f"/cert/{path}/practice",
        source_level_labels=syllabus.SOURCE_LEVEL_LABELS,
    )


def render_syllabus_practice(path: str):
    """按大纲练习页（范围选择面板，图 3）：服务端渲染选项，前端提交 scope 组卷。"""
    leaf = catalog.get_leaf(path)
    if not leaf or leaf.get("kind") == "quiz":
        return render_template("404.html", seo={"title": "页面不存在 - 认证题库网"}), 404
    category = bank.get_category_by_path(path)
    if not category:
        return render_template("404.html", seo={"title": "页面不存在 - 认证题库网"}), 404
    try:
        options = syllabus.practice_options(path)
    except syllabus.SyllabusError as exc:
        return render_template(
            "404.html",
            seo=seo_util.page("按大纲练习暂不可用 - 认证题库网", exc.message,
                              f"/cert/{path}/practice", robots="noindex,follow"),
        ), 404
    user = security.resolve_current_user()
    preselect_domain = (request.args.get("domain") or "").strip().upper()
    try:
        preselect_node = int(request.args.get("node") or 0)
    except (TypeError, ValueError):
        preselect_node = 0
    mode = "all"
    if preselect_node:
        mode = "nodes"
    elif preselect_domain:
        mode = "domains"
    elif request.args.get("scope") == "bank":
        mode = "bank"
    title = f"{category['cert_name']}按大纲练习 - 认证题库网"
    seo = seo_util.page(
        title,
        f"按{syllabus.SOURCE_LEVEL_LABELS.get(options.get('source_level') or 'B', '官方')}大纲选择知识域 / 知识点、"
        f"题量与题型组卷练习：{options['version']} 大纲共 {len(options['domains'])} 个知识域。",
        f"/cert/{path}/practice",
        robots="noindex,follow",
    )
    return render_template(
        "syllabus_practice.html",
        seo=seo,
        leaf=leaf,
        category=category,
        options=options,
        cert=options["cert"],
        mode=mode,
        preselect_domain=preselect_domain,
        preselect_node=preselect_node,
        user=user,
        logged_in=bool(user),
        cert_url=f"/cert/{path}",
        syllabus_url=f"/cert/{path}/syllabus",
        crumbs=catalog.breadcrumbs_for_path(path) + [
            {"label": "考试大纲", "url": f"/cert/{path}/syllabus"},
            {"label": "按大纲练习", "url": f"/cert/{path}/practice"},
        ],
    )


def render_leaf(path: str):
    leaf = catalog.get_leaf(path)
    if not leaf:
        return render_template("404.html", seo={"title": "页面不存在 - 认证题库网"}), 404
    if leaf.get("kind") == "quiz":
        return redirect(leaf["url"], code=301)
    category = bank.get_category_by_path(path)
    if not category:
        return render_template("404.html", seo={"title": "认证暂未开放 - 认证题库网"}), 404

    intro = bank.get_intro(category["id"]) or {
        "positioning": leaf["positioning"], "audience": leaf["audience"],
        "exam_topics": leaf["topics"], "difficulty": leaf["difficulty"],
        "advice": leaf["advice"], "summary": leaf["summary"],
    }
    user = security.resolve_current_user()
    summary = quiz_service.category_summary(category["id"], user["id"] if user else None)

    page = max(1, int(request.args.get("page") or 1))
    listing = bank.list_questions(category["id"], page=page, page_size=8)
    for item in listing["questions"]:
        item["type_label"] = TYPE_LABELS.get(item["type"], item["type"])

    # 该认证下已发布的模拟题库：管理员在后台建好、发布后立即出现在这里
    banks = practice_bank.list_banks(
        user_id=int(user["id"]) if user else 0,
        cert_path=path,
    )
    bank_total = sum(int(b.get("question_count") or b.get("total_questions") or 0) for b in banks)

    # v1.2 考试大纲：已发布现行大纲才渲染认证页模块，没有时回退 intro.exam_topics
    current_syllabus = syllabus.current_syllabus(category["id"])
    title = category.get("seo_title") or leaf["seo_title"]
    keywords = category.get("seo_keywords") or leaf["keywords"]
    description = (category.get("seo_description") or leaf["seo_description"]
                   or (intro.get("summary") or "")[:110])
    crumbs = catalog.breadcrumbs_for_path(path)
    # 实操类认证（Linux 基金会 / 红帽）强制声明：选择题模拟不能替代动手练习
    vendor_notice = CERT_NOTICES.get(leaf.get("vendor_slug") or "", "")
    prereq_notice = PREREQ_NOTICES.get(str(leaf.get("prerequisite") or ""), "")
    seo = seo_util.page(
        title, description, f"/cert/{path}",
        keywords=keywords,
        jsonld=seo_util.graph(
            seo_util.breadcrumb_node(crumbs),
            seo_util.learning_resource_node(
                f"{category['cert_name']}题库", description, f"/cert/{path}",
                level=intro.get("difficulty") or category.get("difficulty"),
                questions=listing["total"],
                vendor=leaf["vendor_name"],
            ),
        ),
    )
    return render_template(
        "cert.html",
        seo=seo,
        mode="leaf",
        leaf=leaf,
        category=category,
        intro=intro,
        summary=summary,
        listing=listing,
        banks=banks,
        bank_total=bank_total,
        difficulty=intro.get("difficulty") or category.get("difficulty") or "进阶",
        related=_related_leaves(leaf),
        ranking=_ranking_block("day", 5),
        crumbs=crumbs,
        vendor_notice=vendor_notice,
        prereq_notice=prereq_notice,
        syllabus=current_syllabus,
    )


# 实操类认证的声明条与前置报考条件（需求 v1.1 第 6.3 节）
CERT_NOTICES = {
    "linuxfoundation": "真实考试为 100% 终端实操任务，本站提供知识点选择题模拟，不能替代动手练习",
    "redhat": "红帽考试为纯实操，全程无选择题，本站题库用于知识点自测",
}
PREREQ_NOTICES = {
    "cka": "报考 CKS 需先持有有效期内的 CKA",
    "rhcsa": "报考 RHCE 需先通过 RHCSA",
}


# ---------------------------------------------------------------------------
# 运维面试题库（kind='quiz'，独立前缀 /interview）
# ---------------------------------------------------------------------------

def _interview_crumbs(leaf: dict | None = None) -> list[dict]:
    crumbs = [{"label": "首页", "url": "/"}, {"label": "面试题库", "url": "/interview"}]
    if leaf:
        crumbs.append({"label": leaf["direction_name"], "url": leaf["url"]})
    return crumbs


@site.route("/interview")
def interview_index_page():
    """面试题库列表：6 个岗位方向 + 每个方向的题量与我的掌握度。"""
    user = security.resolve_current_user()
    user_id = int(user["id"]) if user else 0
    directions = interview.directions_payload(user_id)
    total_questions = sum(int(d.get("total") or 0) for d in directions)
    crumbs = _interview_crumbs()
    title = "运维面试题库 - Linux / Kubernetes / 云平台 / 网络 / DevOps 面试题与参考答案 - 认证题库网"
    description = (
        "按 Linux 系统运维、Kubernetes 云原生、云平台、网络排障、DevOps / CI-CD、"
        "数据库运维六大方向收录运维面试真题，每题给出参考答案、关键点与面试官追问，"
        "登录后可查看答案并自评掌握度。"
    )
    seo = seo_util.page(
        title, description, "/interview",
        keywords="运维面试题,Linux面试题,Kubernetes面试题,云平台面试题,网络排障面试题,"
                 "DevOps面试题,数据库运维面试题,SRE面试题",
        jsonld=seo_util.graph(
            seo_util.breadcrumb_node(crumbs),
            seo_util.collection_node("运维面试题库", description, "/interview"),
        ),
    )
    return render_template(
        "interview.html",
        seo=seo,
        mode="list",
        directions=directions,
        total_questions=total_questions,
        crumbs=crumbs,
        logged_in=bool(user),
    )


@site.route("/interview/<direction_slug>")
def interview_direction_page(direction_slug: str):
    """方向题列表：题干与考点公开可索引，答案必须登录后通过 /reveal 获取。"""
    leaf = catalog.get_interview_direction(direction_slug)
    if not leaf:
        return render_template("404.html", seo={"title": "页面不存在 - 认证题库网"}), 404
    user = security.resolve_current_user()
    user_id = int(user["id"]) if user else 0
    stats = interview.progress(direction_slug, user_id)
    page = max(1, int(request.args.get("page") or 1))
    filter_ = (request.args.get("filter") or "all").strip().lower()
    if filter_ not in interview.FILTERS:
        filter_ = "all"
    listing = interview.list_questions(
        direction_slug, user_id=user_id, page=page, page_size=20, filter_=filter_,
    )
    crumbs = _interview_crumbs(leaf)
    title = leaf["seo_title"]
    description = leaf.get("seo_description") or (
        f"{leaf['direction_name']}面试题汇总：共 {stats['total']} 道运维面试真题，"
        "含参考答案、关键点与追问，登录后可查看答案并自评掌握度。"
    )
    seo = seo_util.page(
        title, description, leaf["url"],
        keywords=leaf.get("keywords") or "",
        jsonld=seo_util.graph(
            seo_util.breadcrumb_node(crumbs),
            seo_util.collection_node(
                f"{leaf['direction_name']}面试题", description, leaf["url"],
            ),
        ),
    )
    return render_template(
        "interview.html",
        seo=seo,
        mode="direction",
        leaf=leaf,
        stats=stats,
        listing=listing,
        crumbs=crumbs,
        filter_=filter_,
        logged_in=bool(user),
    )


@site.route("/interview/<direction_slug>/practice")
def interview_practice_page(direction_slug: str):
    """面试刷题页：必须登录；未登录 302 到 /login?next=... 并保留 ?q= 定位。"""
    leaf = catalog.get_interview_direction(direction_slug)
    if not leaf:
        return render_template("404.html", seo={"title": "页面不存在 - 认证题库网"}), 404
    next_path = f"/interview/{direction_slug}/practice"
    query = request.query_string.decode("utf-8", "ignore")
    if query:
        next_path = f"{next_path}?{query}"
    user = security.resolve_current_user()
    if not user:
        return redirect("/login?next=" + quote(next_path, safe=""))
    user_id = int(user["id"])
    stats = interview.progress(direction_slug, user_id)
    initial_q = (request.args.get("q") or "").strip()
    seo = seo_util.page(
        f"{leaf['direction_name']}面试题刷题 - 认证题库网",
        f"按「到期复习 → 未自评 → 薄弱优先」组卷的{leaf['direction_name']}面试题刷题，"
        "支持查看参考答案、关键点与追问并自评掌握度。",
        next_path,
        robots="noindex,nofollow",
    )
    return render_template(
        "interview_practice.html",
        seo=seo,
        leaf=leaf,
        stats=stats,
        directions=interview.directions_payload(user_id),
        initial_q=initial_q,
        crumbs=_interview_crumbs(leaf),
    )


# ---------------------------------------------------------------------------
# 每日答题
# ---------------------------------------------------------------------------

@site.route("/daily-quiz")
def daily_quiz_page():
    tree = _tree_with_counts()
    preselect = (request.args.get("category") or "").strip()
    preselect_id = ""
    if preselect:
        cat = bank.get_category_by_path(preselect) or (
            bank.get_category(int(preselect)) if preselect.isdigit() else None
        )
        if cat:
            preselect_id = cat["id"]
            preselect = cat["path_slug"]
    seo = seo_util.page(
        "每日答题 - 认证题库随机 10 题在线练习 - 认证题库网",
        "选择厂商、方向与等级，从对应认证题库随机抽取 10 道题，答对 1 题得 1 分、答错得 0 分，"
        "交卷后立即查看得分、正确率与错题解析。",
        "/daily-quiz",
        keywords="每日答题,认证题库,在线刷题,随机10题,认证考试模拟",
        jsonld=seo_util.graph(seo_util.webpage_node(
            "每日答题 - 认证题库随机 10 题在线练习",
            "从阿里云、华为、AWS、思科认证题库随机抽 10 题，交卷后查看得分与错题解析。",
            "/daily-quiz",
        )),
    )
    return render_template(
        "daily_quiz.html",
        seo=seo,
        tree=tree,
        preselect=preselect,
        preselect_id=preselect_id,
        type_labels=TYPE_LABELS,
        ranking=_ranking_block("day", 5),
    )


def _syllabus_json_error(message: str, status: int = 400, code: str = ""):
    return jsonify({"ok": False, "error": message, "code": code}), status


@site.route("/api/certs/<path:path_slug>/syllabus")
def api_certs_syllabus(path_slug: str):
    """公开接口：认证现行已发布大纲（?v= 指定历史版本，只读）。"""
    if (path_slug or "").startswith("interview/"):
        return _syllabus_json_error("认证不存在", 404, "NOT_FOUND")
    version = (request.args.get("v") or "").strip() or None
    try:
        data = syllabus.public_syllabus(path_slug, version=version)
    except syllabus.SyllabusError as exc:
        return _syllabus_json_error(exc.message, exc.status, exc.code)
    return jsonify({"ok": True, "data": data})


@site.route("/api/certs/<path:path_slug>/syllabus/versions")
def api_certs_syllabus_versions(path_slug: str):
    if (path_slug or "").startswith("interview/"):
        return _syllabus_json_error("认证不存在", 404, "NOT_FOUND")
    try:
        items = syllabus.versions(path_slug)
    except syllabus.SyllabusError as exc:
        return _syllabus_json_error(exc.message, exc.status, exc.code)
    return jsonify({"ok": True, "data": {"versions": items, "cert_path": path_slug.strip("/")}})


@site.route("/api/certs/<path:path_slug>/practice/options")
def api_certs_practice_options(path_slug: str):
    if (path_slug or "").startswith("interview/"):
        return _syllabus_json_error("认证不存在", 404, "NOT_FOUND")
    try:
        data = syllabus.practice_options(path_slug)
    except syllabus.SyllabusError as exc:
        return _syllabus_json_error(exc.message, exc.status, exc.code)
    return jsonify({"ok": True, "data": data})


@site.route("/api/cert/tree")
def api_tree():
    return jsonify({"ok": True, "data": {"tree": _tree_with_counts()}})


@site.route("/api/cert/<path:path_slug>/intro")
def api_intro(path_slug: str):
    # 面试方向不是认证，简介接口不对外暴露
    if (path_slug or "").startswith("interview/"):
        return _json_error("认证分类不存在", 404)
    category = bank.get_category_by_path(path_slug)
    if not category:
        return _json_error("认证分类不存在", 404)
    intro = bank.get_intro(category["id"]) or {}
    return jsonify({"ok": True, "data": {
        "category": category,
        "intro": intro,
        "question_count": bank.count_questions(category["id"]),
    }})


@site.route("/api/quiz/start", methods=["POST"])
@security.api_user_required
def api_quiz_start():
    payload = request.get_json(silent=True) or {}
    raw = payload.get("category_id") or payload.get("category") or payload.get("path")
    category_id = 0
    if str(raw).isdigit():
        category_id = int(raw)
    elif isinstance(raw, str) and raw:
        cat = bank.get_category_by_path(raw)
        category_id = cat["id"] if cat else 0
    if not category_id:
        return _json_error("请选择认证分类")
    try:
        data = quiz_service.start(category_id)
    except ValueError as exc:
        return _json_error(str(exc), 409)
    return jsonify({"ok": True, "data": data})


@site.route("/api/quiz/submit", methods=["POST"])
@security.api_user_required
def api_quiz_submit():
    payload = request.get_json(silent=True) or {}
    try:
        category_id = int(payload.get("category_id") or 0)
    except (TypeError, ValueError):
        category_id = 0
    if not category_id:
        return _json_error("缺少认证分类")
    try:
        data = quiz_service.grade(
            category_id,
            payload.get("question_ids") or [],
            payload.get("answers") or {},
            payload.get("duration") or 0,
            payload.get("started_at") or "",
            source=str(payload.get("source") or ""),
        )
    except PermissionError as exc:
        return _json_error(str(exc), 401)
    except ValueError as exc:
        return _json_error(str(exc), 400)
    return jsonify({"ok": True, "data": data})


# ---------------------------------------------------------------------------
# 排行榜 / 个人荣誉
# ---------------------------------------------------------------------------

@site.route("/ranking")
def ranking_page():
    """v2.3：榜单收敛到首页，旧地址 302 回首页，避免用户踩空。"""
    return redirect(url_for("index") + "#syl-rank", code=302)


@site.route("/api/ranking")
def api_ranking():
    limit = request.args.get("limit", "20")
    try:
        limit = max(1, min(100, int(limit)))
    except ValueError:
        limit = 20
    user = security.resolve_current_user()
    data = bank.ranking_payload(_period(), limit, user["id"] if user else None)
    return jsonify({"ok": True, "data": data})


@site.route("/profile")
@security.login_required
def profile_page():
    """个人中心：账号信息 + 荣誉档案 + 排名 + 历史记录（原 /honors 的内容已并入）。"""
    user = security.resolve_current_user()
    data = bank.my_honors(user["id"], 50)
    ranks = {p: bank.user_rank(p, user["id"]) for p in ("day", "week", "total")}
    profile = account.profile_payload(user["id"])
    seo = {
        "title": "个人中心 - 我的答题记录与荣誉 - 认证题库网",
        "keywords": "个人中心,答题记录,积分,荣誉徽章,认证刷题",
        "description": "个人中心汇总我的累计积分、最佳成绩、答题次数、荣誉徽章、日/周/总排名与历史答题记录。",
        "canonical": "/profile",
        "robots": "noindex,follow",
    }
    return render_template(
        "profile.html",
        seo=seo,
        user=user,
        profile=profile,
        avatar_url=dicebear_avatar(user["username"]),
        stats=data["stats"],
        badges=data["badges"],
        records=data["records"],
        recent=data["recent"],
        earned=[b for b in data["badges"] if b["earned"]],
        ranks=ranks,
    )


@site.route("/honors")
def honors_legacy():
    """个人荣誉已并入个人中心，保留旧地址做 301，避免历史链接与收藏失效。"""
    return redirect(url_for("site.profile_page"), code=301)


@site.route("/api/profile/me")
@site.route("/api/honors/me")  # 兼容旧调用方
@security.api_user_required
def api_profile_me():
    user = security.resolve_current_user()
    data = bank.my_honors(user["id"], 50)
    data["ranks"] = {p: bank.user_rank(p, user["id"]) for p in ("day", "week", "total")}
    data["avatar"] = dicebear_avatar(user["username"])
    return jsonify({"ok": True, "data": data})


# ---------------------------------------------------------------------------
# SEO 辅助
# ---------------------------------------------------------------------------

@site.route("/robots.txt")
def robots():
    """只放行内容页；登录态、接口、一次性操作页全部挡在爬虫之外。"""
    base = seo_util.base_url()
    lines = [
        "User-agent: *",
        "Allow: /",
        "Disallow: /admin",
        "Disallow: /api/",
        "Disallow: /profile",
        "Disallow: /quiz/",
        "Disallow: /result/",
        "Disallow: /wrong",
        "Disallow: /score/",
        "Disallow: /date/",
        "Disallow: /import",
        "Disallow: /export/",
        "Disallow: /leaderboard",
        "Disallow: /login",
        "Disallow: /register",
        "Disallow: /forgot-password",
        "Disallow: /reset-password",
        "Disallow: /interview/*/practice",
        "",
        "Sitemap: " + base + "/sitemap.xml",
    ]
    return "\n".join(lines), 200, {"Content-Type": "text/plain; charset=utf-8"}


@site.route("/sitemap.xml")
def sitemap():
    """公开可索引页面清单：首页 + 每日答题 + 厂商/方向/认证三级页。"""
    base = seo_util.base_url()
    today = date.today().isoformat()
    urls = [
        (base + "/", "1.0", "daily", today),
        (base + "/daily-quiz", "0.9", "daily", today),
    ]
    # v1.2：已发布大纲的认证追加考试大纲详情页（历史版本与练习页不收录）
    try:
        conn = bank._conn()
        try:
            syl_paths = {
                row["path_slug"] for row in conn.execute(
                    "SELECT c.path_slug FROM cert_syllabi s "
                    "JOIN cert_categories c ON c.id = s.category_id "
                    "WHERE s.status = 'published' AND c.status = 'active'"
                ).fetchall()
            }
        finally:
            conn.close()
    except Exception:  # noqa: BLE001 - 旧库尚未迁移时不影响 sitemap
        syl_paths = set()
    for vendor in catalog.cert_vendors():
        urls.append((base + f"/cert/{vendor['slug']}", "0.9", "weekly", ""))
        for direction in vendor["directions"]:
            urls.append((base + f"/cert/{vendor['slug']}/{direction['slug']}", "0.8", "weekly", ""))
            levels = direction.get("levels") or ()
            if not levels:
                leaf_path = f"{vendor['slug']}/{direction['slug']}"
                if leaf_path in syl_paths:
                    urls.append((base + f"/cert/{leaf_path}/syllabus", "0.7", "weekly", ""))
            for level in levels:
                leaf_path = f"{vendor['slug']}/{direction['slug']}/{level['slug']}"
                urls.append((base + f"/cert/{leaf_path}", "0.7", "weekly", ""))
                if leaf_path in syl_paths:
                    urls.append((base + f"/cert/{leaf_path}/syllabus", "0.7", "weekly", ""))
    # 面试题库：只收录公开的列表页与方向页，/practice 需登录不收录
    urls.append((base + "/interview", "0.9", "weekly", today))
    for leaf in catalog.interview_leaves():
        urls.append((base + leaf["url"], "0.8", "weekly", ""))
    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for loc, priority, freq, lastmod in urls:
        item = f"  <url><loc>{loc}</loc>"
        if lastmod:
            item += f"<lastmod>{lastmod}</lastmod>"
        item += f"<changefreq>{freq}</changefreq><priority>{priority}</priority></url>"
        parts.append(item)
    parts.append("</urlset>")
    return "\n".join(parts), 200, {"Content-Type": "application/xml; charset=utf-8"}


# ---------------------------------------------------------------------------
# 旧地址兼容（301 到新结构，避免死链）
# ---------------------------------------------------------------------------

LEGACY_MAP = {
    "aca": "aliyun/aca",
    "acp": "aliyun/acp",
    "acp-cloud-computing": "aliyun/acp/cloud",
    "ace": "aliyun/ace",
    "hcip-datacom": "huawei/datacom/hcip",
    "hcip-cloud": "huawei/cloud/hcip",
    "hcip-security": "huawei/security/hcip",
    "hcip-storage": "huawei/storage/hcip",
    "aws-solutions-architect": "aws/solutions-architect/associate",
    "aws-cloud-practitioner": "aws/cloud-practitioner",
    "aws-devops-engineer": "aws/devops",
    "ccna": "cisco/ccna",
    "ccnp": "cisco/ccnp/enterprise",
}


@site.route("/certification")
@site.route("/certification/<slug>")
def legacy_cert(slug: str = ""):
    if not slug:
        return redirect("/cert/aliyun", code=301)
    target = LEGACY_MAP.get(slug, "")
    if target and catalog.get_leaf(target):
        return redirect(f"/cert/{target}", code=301)
    return redirect("/", code=301)


@site.route("/practice")
def practice_page():
    """独立题库目录已下线：题库改为直接展示在各认证详情页。

    保留这条 301 只是为了让旧书签和外链不至于 404。
    """
    return redirect("/", code=301)


@site.route("/practice/<slug>")
def practice_bank_page(slug: str):
    """模拟答题页：题面与选项由前端按场次拉取，答案在交卷前不下发。"""
    bank_row = practice_bank.get_bank(slug)
    if not bank_row or bank_row.get("status") == "draft":
        return render_template("404.html", seo={"title": "题库不存在 - 认证题库网"}), 404
    user = security.resolve_current_user()
    user_id = int(user["id"]) if user else 0
    state = practice_bank.user_bank_state(user_id, bank_row)
    title = f"{bank_row['name']} · 模拟答题 - 认证题库网"
    seo = seo_util.page(
        title,
        f"{bank_row['name']}：共 {bank_row['total_questions']} 题，"
        f"满分 {int(float(bank_row['total_score']))} 分，"
        f"{int(float(bank_row['pass_score']))} 分合格，限时 {bank_row['duration_minutes']} 分钟。",
        f"/practice/{slug}",
        robots="noindex,follow",
    )
    return render_template(
        "bank_quiz.html",
        seo=seo,
        bank=state,
        bank_status=bank_row.get("status"),
        session_token=(request.args.get("session") or "").strip(),
        user_id=user_id,
    )
