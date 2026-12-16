"""v1.2 回归测试：考试大纲数据迁移、公开视图、后台 CRUD/发布校验、按大纲组卷。

使用独立临时 SQLite 库，不触碰 data/quiz.db。直接运行：
    .venv/Scripts/python.exe test_syllabus.py

覆盖 v1.2 验收清单的主要路径：
1. init_db 幂等：40 认证 / 249 域 / 504 知识点 / 配额 2985；
2. 公开接口 + 大纲页 / 认证页模块 / sitemap；
3. 后台列表、汇总、CSV 导出（BOM）、权限 401；
4. 草稿创建 / 结构保存 / 发布硬校验 / 克隆换版自动下线旧版；
5. 按大纲组卷：按域权重分配、题型配比、无重复、时长封顶、计分每题 1 分；
6. 错误码 BAD_SCOPE / SYLLABUS_NOT_FOUND / NO_QUESTIONS。
"""
from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path

import models

_TMP_DIR = Path(tempfile.mkdtemp(prefix="daily_quiz_syllabus_"))
models.DB_PATH = _TMP_DIR / "quiz.db"

import auth  # noqa: E402
import practice_bank  # noqa: E402
import syllabus  # noqa: E402
import test_support  # noqa: E402
from app import app  # noqa: E402

HCIA_PATH = "huawei/datacom/hcia"


def setup() -> None:
    models.init_db()
    auth.create_default_users()


def _category(path: str) -> dict:
    conn = models.get_conn()
    try:
        row = conn.execute("SELECT * FROM cert_categories WHERE path_slug = ?", (path,)).fetchone()
    finally:
        conn.close()
    assert row, f"认证分类不存在：{path}"
    return dict(row)


def _current_sid(path: str) -> int:
    cat = _category(path)
    conn = models.get_conn()
    try:
        row = conn.execute(
            "SELECT id FROM cert_syllabi WHERE category_id = ? AND status = 'published' "
            "ORDER BY id DESC LIMIT 1", (cat["id"],)
        ).fetchone()
    finally:
        conn.close()
    assert row, f"{path} 没有已发布大纲"
    return int(row["id"])


def _admin_client():
    client = app.test_client()
    assert test_support.login(client, "admin", "admin123").status_code == 302
    return client


def _user_client():
    client = app.test_client()
    assert test_support.login(client, "user", "user123").status_code == 302
    return client


def check_seed_and_migration() -> None:
    conn = models.get_conn()
    try:
        counts = {
            "syllabi": conn.execute("SELECT COUNT(*) AS n FROM cert_syllabi").fetchone()["n"],
            "domains": conn.execute("SELECT COUNT(*) AS n FROM syllabus_domains").fetchone()["n"],
            "nodes": conn.execute("SELECT COUNT(*) AS n FROM syllabus_nodes").fetchone()["n"],
            "quota": conn.execute("SELECT COALESCE(SUM(quota), 0) AS n FROM syllabus_nodes").fetchone()["n"],
        }
    finally:
        conn.close()
    assert counts == {"syllabi": 40, "domains": 249, "nodes": 504, "quota": 2985}, counts
    # 重复初始化必须幂等
    models.init_db()
    conn = models.get_conn()
    try:
        again = conn.execute("SELECT COUNT(*) AS n FROM cert_syllabi").fetchone()["n"]
    finally:
        conn.close()
    assert again == 40
    listing = syllabus.admin_list()
    s = listing["summary"]
    assert s["total_certs"] == 40 and s["published"] == 40 and s["missing"] == 0
    assert s["node_total"] == 504 and s["quota_total"] == 2985 and s["quota_pct"] == 0.0
    print("1) 迁移幂等 + 40 套考纲 / 249 域 / 504 知识点 / 配额 2985  ✅")


def check_public_views() -> None:
    client = app.test_client()
    api = client.get("/api/certs/" + HCIA_PATH + "/syllabus")
    assert api.status_code == 200, api.get_data(as_text=True)
    data = api.get_json()["data"]
    assert data["syllabus"]["version"] == "V2.0"
    assert data["syllabus"]["exam_code"] == "H12-811"
    assert len(data["domains"]) >= 8
    assert sum(d["quota"] for d in data["domains"]) == 100

    versions = client.get("/api/certs/" + HCIA_PATH + "/syllabus/versions")
    assert versions.status_code == 200 and versions.get_json()["data"]["versions"]

    options = client.get("/api/certs/" + HCIA_PATH + "/practice/options")
    assert options.status_code == 200
    opt = options.get_json()["data"]
    # total_questions 是大纲声明题量；total 是当前已挂载的可练题数（新库尚无题库故为 0）
    assert opt["syllabus_id"] == _current_sid(HCIA_PATH)
    assert opt["total_questions"] == 100 and opt["total"] == 0

    html = client.get("/cert/" + HCIA_PATH).get_data(as_text=True)
    assert "官方大纲" in html and "syllabus-module" in html, "认证页缺少大纲模块"
    detail = client.get("/cert/" + HCIA_PATH + "/syllabus").get_data(as_text=True)
    assert "H12-811" in detail and "V2.0" in detail and "按大纲刷题" in detail
    assert 'class="syl-layout"' in detail
    # 大纲页为「目录 + 主内容」两栏，禁止再出现空的第三列导致右侧留白
    css = (Path(__file__).resolve().parent / "static" / "practice.css").read_text(encoding="utf-8")
    assert ".syl-layout { display: grid; grid-template-columns: 232px minmax(0, 1fr);" in css
    assert "grid-template-columns: 232px minmax(0, 1fr) 300px" not in css
    assert client.get("/cert/" + HCIA_PATH + "/practice?scope=syllabus").status_code == 200
    sitemap = client.get("/sitemap.xml").get_data(as_text=True)
    assert "/cert/" + HCIA_PATH + "/syllabus" in sitemap
    assert client.get("/api/certs/interview/huawei/syllabus").status_code == 404
    print("2) 公开接口 / 大纲详情页 / 练习页 / sitemap / interview 隔离  ✅")


def _seed_bank(sid: int) -> tuple[int, dict[int, int]]:
    """为 HCIA 大纲建一套 100 题题库（每知识点按配额挂题），返回题库 id 与 节点->题型。"""
    cat = _category(HCIA_PATH)
    full = syllabus.get_detail(sid)
    plan: list[tuple[int, int]] = []  # (node_id, quota)
    for dom in full["domains"]:
        for node in dom["nodes"]:
            plan.append((int(node["id"]), int(node["quota"])))
    total = sum(q for _, q in plan)
    assert total == 100, total
    single_total = 70
    bank = practice_bank.create_bank({
        "name": "v1.2 大纲回归题库",
        "slug": "syllabus-regression-bank",
        "cert_path": cat["path_slug"],
        "bank_mode": "exam",
        "rule_code": "custom",
        "total_questions": total,
        "single_count": single_total,
        "multiple_count": total - single_total,
        "total_score": total,
        "pass_score": 60,
        "duration_minutes": 90,
    }, created_by="test")
    bid = int(bank["id"])
    syllabus.bind_questions(sid, [], bank_id=bid, operator="test")

    made = 0
    by_node: dict[int, list[int]] = {}
    for node_id, quota in plan:
        ids = []
        for _ in range(quota):
            qtype = "single" if made < single_total else "multiple"
            made += 1
            created = practice_bank.add_question(bid, {
                "type": qtype,
                "question": f"回归测试题 {made}：下面的描述是否正确？",
                "options": {"A": "正确", "B": "错误", "C": "无法判断", "D": "以上都不对"},
                "answer": ["A"] if qtype == "single" else ["A", "B"],
                "explanation": "测试解析",
            })
            ids.append(int(created["id"]))
        by_node[node_id] = ids
        syllabus.bind_questions(sid, ids, node_id=node_id, operator="test")

    practice_bank.set_bank_status(bid, "published")
    syllabus.invalidate_stats(sid)
    return bid, by_node


def check_scoped_practice(sid: int, bid: int) -> None:
    client = _user_client()
    # 未登录不可组卷
    assert app.test_client().post("/api/practice/sessions", json={
        "scope": {"type": "syllabus", "syllabus_id": sid}
    }).status_code == 401

    full = syllabus.public_syllabus(HCIA_PATH)
    domains = full["domains"][:3]
    codes = [d["code"] for d in domains]
    weight_sum = sum(float(d["weight"]) for d in domains)
    scope = {
        "type": "syllabus",
        "syllabus_id": sid,
        "domain_codes": codes,
        "count": 20,
        "types": "mixed",
    }
    res = client.post("/api/practice/sessions", json={"scope": scope, "cert_path": HCIA_PATH})
    assert res.status_code == 200, res.get_data(as_text=True)
    session = res.get_json()["data"]["session"]
    sj = session["scope_json"]
    assert sj["type"] == "syllabus" and sj["syllabus_id"] == sid
    assert set(sj["applied"].keys()) == set(codes), sj["applied"]
    assert sum(sj["applied"].values()) == 20
    for d in domains:
        ideal = 20 * float(d["weight"]) / weight_sum
        assert abs(sj["applied"][d["code"]] - ideal) <= 1.05, (d["code"], sj["applied"], ideal)
    assert sj["by_type"]["single"] + sj["by_type"]["multiple"] == 20
    assert sj["duration_minutes"] > 0 and sj["duration_minutes"] <= full["syllabus"]["duration_minutes"]
    qids = [int(q["id"]) for q in session["questions"]]
    assert session["total"] == 20
    assert len(qids) == 20 == len(set(qids)), "组卷题目不能重复"

    # 只答对 5 题：计分必须是每题 1 分，满分 = 实际抽题数
    conn = models.get_conn()
    try:
        answers = {
            int(qid): dict(conn.execute(
                "SELECT answer FROM bank_questions WHERE id = ?", (qid,)
            ).fetchone())["answer"]
            for qid in qids[:5]
        }
    finally:
        conn.close()
    for qid, raw in answers.items():
        r = client.post("/api/practice/sessions/" + session["token"] + "/answer",
                        json={"question_id": qid, "answer": json.loads(raw)})
        assert r.status_code == 200, r.get_data(as_text=True)
    sub = client.post("/api/practice/sessions/" + session["token"] + "/submit")
    assert sub.status_code == 200, sub.get_data(as_text=True)
    result = client.get("/api/practice/sessions/" + session["token"] + "/result")
    assert result.status_code == 200
    payload = result.get_json()["data"]["result"]
    assert result.get_json()["data"]["scope_json"]["type"] == "syllabus"
    assert abs(float(payload["score"]) - 5.0) < 0.01, payload["score"]
    assert abs(float(payload["total_score"]) - 20.0) < 0.01, payload["total_score"]
    assert abs(float(payload["pass_score"]) - round(60 / 100 * 20, 2)) < 0.01

    # 错误码
    bad = client.post("/api/practice/sessions", json={
        "scope": {"type": "syllabus", "syllabus_id": sid, "count": 0}
    })
    assert bad.status_code == 400 and bad.get_json()["code"] == "BAD_SCOPE"
    missing = client.post("/api/practice/sessions", json={
        "scope": {"type": "syllabus", "syllabus_id": 999999}
    })
    assert missing.status_code == 404 and missing.get_json()["code"] == "SYLLABUS_NOT_FOUND"
    empty = client.post("/api/practice/sessions", json={
        "scope": {"type": "syllabus", "syllabus_id": sid, "node_ids": [999999]}
    })
    assert empty.status_code == 422 and empty.get_json()["code"] == "NO_QUESTIONS"
    assert "available" in empty.get_json()
    print("3) 按大纲组卷 / 域权重偏差 ≤1 / 计分 1 分每题 / 三类错误码  ✅")


def check_admin_syllabus(sid: int, bid: int) -> None:
    anonymous = app.test_client()
    assert anonymous.get("/api/admin/syllabi").status_code == 401
    admin = _admin_client()

    listing = admin.get("/api/admin/syllabi?page=1&page_size=10")
    assert listing.status_code == 200
    data = listing.get_json()["data"]
    assert len(data["items"]) == 10 and data["total"] == 40 and data["pages"] == 4
    filtered = admin.get("/api/admin/syllabi?q=H12-811")
    assert filtered.status_code == 200
    assert any(x["path_slug"] == HCIA_PATH for x in filtered.get_json()["data"]["items"])
    only_gap = admin.get("/api/admin/syllabi?gap=1&q=H12-811")
    assert only_gap.get_json()["data"]["total"] == 0, "HCIA 100 题全部挂载后不应出现在缺口清单"

    csv = admin.get("/api/admin/syllabi/export?gap=1")
    assert csv.status_code == 200
    assert csv.get_data().startswith(b"\xef\xbb\xbf"), "CSV 需带 UTF-8 BOM"

    detail = admin.get("/api/admin/syllabi/" + str(sid))
    assert detail.status_code == 200
    d = detail.get_json()["data"]["syllabus"]
    assert len(d["checks"]) == 9 and d["publish_ok"] is True
    assert d["can_edit"] is False, "已发布版本不可直接编辑"
    assert d["stats"]["node_covered"] == 24

    gaps = admin.get("/api/admin/syllabi/" + str(sid) + "/gaps")
    assert gaps.status_code == 200 and gaps.get_json()["data"]["total_gap"] == 0

    # 锁定：已发布不可保存
    locked = admin.put("/api/admin/syllabi/" + str(sid), json={"notes": "test"})
    assert locked.status_code == 409 and locked.get_json()["code"] == "PUBLISHED_LOCKED"

    # 克隆 → 新草稿 → 改挂题库 → 发布 → 旧版自动 retired
    clone = admin.post("/api/admin/syllabi/" + str(sid) + "/clone", json={"version": "V2.1-test"})
    assert clone.status_code == 200, clone.get_data(as_text=True)
    new_id = int(clone.get_json()["data"]["id"])
    bind = admin.post("/api/admin/syllabi/" + str(new_id) + "/bind", json={"bank_id": bid})
    assert bind.status_code == 200, bind.get_data(as_text=True)
    pub = admin.post("/api/admin/syllabi/" + str(new_id) + "/publish")
    assert pub.status_code == 200, pub.get_data(as_text=True)
    assert pub.get_json()["data"]["syllabus"]["status"] == "published"

    conn = models.get_conn()
    try:
        old = conn.execute("SELECT status, effective_to FROM cert_syllabi WHERE id = ?", (sid,)).fetchone()
    finally:
        conn.close()
    assert dict(old)["status"] == "retired" and dict(old)["effective_to"]
    versions = app.test_client().get("/api/certs/" + HCIA_PATH + "/syllabus/versions")
    assert versions.get_json()["data"]["versions"][0]["version"] == "V2.1-test"
    assert app.test_client().get("/api/certs/" + HCIA_PATH + "/syllabus").get_json()["data"]["is_current"]

    # 草稿结构保存 + 权重校验拦截
    draft_cat = _category("aws/security")
    created = admin.post("/api/admin/syllabi", json={
        "category_id": draft_cat["id"], "exam_code": "SAA-C03", "version": "TEST-DRAFT",
    })
    assert created.status_code == 200, created.get_data(as_text=True)
    draft_id = int(created.get_json()["data"]["id"])
    payload = {
        "total_questions": 4, "single_count": 3, "multiple_count": 1,
        "duration_minutes": 30, "pass_score": 3, "checked_at": "2026-12-15",
        "source_level": "A",
        "domains": [{
            "name": "测试域", "weight": 99,
            "nodes": [{"name": "知识点一", "quota": 2}, {"name": "知识点二", "quota": 2}],
        }],
    }
    saved = admin.put("/api/admin/syllabi/" + str(draft_id), json=payload)
    assert saved.status_code == 200, saved.get_data(as_text=True)
    assert [x["code"] for x in saved.get_json()["data"]["syllabus"]["domains"][0]["nodes"]] == ["D1-01", "D1-02"]
    rejected = admin.post("/api/admin/syllabi/" + str(draft_id) + "/publish")
    assert rejected.status_code == 400 and rejected.get_json()["code"] == "PUBLISH_INVALID"
    assert any(c["key"] == "weight_sum" for c in rejected.get_json()["errors"])
    payload["domains"][0]["weight"] = 100
    assert admin.put("/api/admin/syllabi/" + str(draft_id), json=payload).status_code == 200
    print("4) 后台列表 / 导出 / 权限 / 发布校验 / 克隆换版自动下线  ✅")


def main() -> None:
    setup()
    try:
        check_seed_and_migration()
        check_public_views()
        sid = _current_sid(HCIA_PATH)
        bid, _nodes = _seed_bank(sid)
        check_scoped_practice(sid, bid)
        check_admin_syllabus(sid, bid)
        print("\nRESULT: PASS — v1.2 考试大纲与按大纲练习全部通过")
    finally:
        shutil.rmtree(_TMP_DIR, ignore_errors=True)


if __name__ == "__main__":
    main()
