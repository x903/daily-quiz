"""按大纲分类题库 v2.8 回归测试。

覆盖两点：
1. 生成器只产出单选题 / 多选题，不再生成判断题（A=正确 / B=错误）；
2. resolve_scope 连续多次抽题的题目顺序应当随机（不按 question_id 升序固定）。

使用独立临时 SQLite 库，不触碰 data/quiz.db 与 Docker MySQL。直接运行：
    .venv/Scripts/python.exe test_syllabus_bank_v28.py
"""
from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

import models

_BASE = Path(__file__).resolve().parent
_TMP_DIR = Path(tempfile.mkdtemp(prefix="daily_quiz_sylbank_"))
models.DB_PATH = _TMP_DIR / "quiz.db"

sys.path.insert(0, str(_BASE / "tools"))

import auth  # noqa: E402
import practice_bank  # noqa: E402
import syllabus  # noqa: E402
from app import app  # noqa: E402
from generate_syllabus_banks import generate_for_domain  # noqa: E402

HCIA_PATH = "huawei/datacom/hcia"


def setup() -> None:
    models.init_db()
    auth.create_default_users()


def check_generator_no_judge() -> None:
    """生成器对少事实域与常规域都只产出 single/multiple，无判断题选项。"""
    cases = [
        ("huawei", 221, "H12-831 · IPv6 路由"),
        ("huawei", 243, "Git"),
        ("aliyun", 11, "提示词工程"),
    ]
    for vendor, did, name in cases:
        qs = generate_for_domain(vendor=vendor, domain_id=did, domain_name=name, per_domain=50)
        assert len(qs) == 50, f"{name} 题数 {len(qs)}"
        assert {q["type"] for q in qs} <= {"single", "multiple"}, f"{name} 含非法题型"
        for q in qs:
            vals = set(q["options"].values())
            assert not ({"正确", "错误"} <= vals), f"{name} 含判断题选项：{q['question']}"
        assert len({q["question"] for q in qs}) == 50, f"{name} 题干重复"
    print("1) 生成器无判断题 / 题型合法 / 题干去重  ✅")


def _category(path: str) -> dict:
    conn = models.get_conn()
    try:
        row = conn.execute("SELECT * FROM cert_categories WHERE path_slug = ?", (path,)).fetchone()
    finally:
        conn.close()
    assert row, path
    return dict(row)


def _current_sid(path: str) -> int:
    cat = _category(path)
    conn = models.get_conn()
    try:
        row = conn.execute(
            "SELECT id FROM cert_syllabi WHERE category_id = ? AND status = 'published'",
            (cat["id"],),
        ).fetchone()
    finally:
        conn.close()
    return int(row["id"])


def _seed_bank(sid: int) -> int:
    """给 HCIA 大纲每个节点挂足量题，确保抽题池充裕。"""
    full = syllabus.get_detail(sid)
    node_count = sum(len(d["nodes"]) for d in full["domains"])
    per_node = 8
    total = node_count * per_node
    # 每节点 20 题：made % 4 == 0 为多选，其余单选
    multi = sum(1 for m in range(1, total + 1) if m % 4 == 0)
    single = total - multi
    cat = _category(HCIA_PATH)
    bank = practice_bank.create_bank({
        "name": "v28 随机性回归题库",
        "slug": "syllabus-random-bank",
        "cert_path": cat["path_slug"],
        "bank_mode": "exam",
        "rule_code": "custom",
        "total_questions": total,
        "single_count": single,
        "multiple_count": multi,
        "total_score": total,
        "pass_score": 60,
        "duration_minutes": 90,
    }, created_by="test")
    bid = int(bank["id"])
    syllabus.bind_questions(sid, [], bank_id=bid, operator="test")
    made = 0
    for dom in full["domains"]:
        for node in dom["nodes"]:
            ids = []
            for _ in range(per_node):
                made += 1
                qtype = "single" if made % 4 else "multiple"
                created = practice_bank.add_question(bid, {
                    "type": qtype,
                    "question": f"随机性回归题 {made}",
                    "options": {"A": f"选项A{made}", "B": f"选项B{made}",
                                "C": f"选项C{made}", "D": f"选项D{made}"},
                    "answer": ["A", "B"] if qtype == "multiple" else ["A"],
                    "explanation": "回归测试",
                    "difficulty": "中等",
                })
                ids.append(int(created["id"]))
            syllabus.bind_questions(sid, ids, node_id=int(node["id"]), operator="test")
    practice_bank.set_bank_status(bid, "published")
    syllabus.invalidate_stats(sid)
    return bid


def check_scope_order_random(sid: int) -> None:
    """连续 8 次组卷，题目顺序不应完全一致，也不应恒为升序。"""
    orders = []
    for _ in range(8):
        res = syllabus.resolve_scope(
            {"type": "syllabus", "syllabus_id": sid, "count": 12, "types": "mixed"},
            cert_path=HCIA_PATH,
        )
        ids = res["question_ids"]
        assert len(ids) == 12, len(ids)
        orders.append(tuple(ids))
    assert len(set(orders)) > 1, "连续 8 次组卷题目顺序完全相同，抽题未随机"
    assert any(o != tuple(sorted(o)) for o in orders), "题目顺序恒为升序，呈现顺序未打乱"
    print("2) resolve_scope 连续抽题顺序随机 / 非升序固定  ✅")


def main() -> None:
    setup()
    try:
        check_generator_no_judge()
        sid = _current_sid(HCIA_PATH)
        _seed_bank(sid)
        check_scope_order_random(sid)
        print("\nRESULT: PASS — 按大纲分类题库 v2.8（无判断题 + 抽题随机）全部通过")
    finally:
        shutil.rmtree(_TMP_DIR, ignore_errors=True)


if __name__ == "__main__":
    main()
