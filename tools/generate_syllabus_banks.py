"""按大纲知识域生成题库数据（不直接写库）。

用法：
    python tools/generate_syllabus_banks.py [--out data/syllabus_banks.json] [--per-domain 50]

设计要点：
- 事实驱动：每个知识域从技术主题事实库取正确/错误陈述对。
- 两类题型：单选题（选正确 / 选错误）、多选题（选所有正确项）。不生成判断题。
- 可复现：以 domain_id 为随机种子，打乱选项与出题顺序。
- 可校验：题量精确、答案合法、题干不重复、解析非空。
- 不覆盖已有题库：输出为 JSON，写库脚本按独立 slug 创建新题库。

事实不足时的兜底：从相邻主题借用事实（在 facts 模块中已按关键词扩展），
并允许同一事实以不同题型出现，确保每域可产出指定题量。
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import db
from facts import facts_for_domain
DEFAULT_OUT = BASE_DIR / "data" / "syllabus_banks.json"

# 事实 = (tag, true_stmt, false_stmt, why)
Fact = tuple[str, str, str, str]

_SELECT_CORRECT = [
    "关于{tag}，下列说法正确的是？",
    "以下关于{tag}的表述，正确的是哪一项？",
    "在{tag}相关表述中，正确的是？",
    "下列对于{tag}的描述，符合事实的是？",
    "就{tag}而言，下面哪个说法是对的？",
    "下列关于{tag}的说法，哪一个是正确的？",
    "从{tag}的角度看，以下表述正确的是？",
    "针对{tag}，正确的描述是？",
    "考察{tag}知识点，下列说法正确的是？",
    "关于{tag}的概念，以下判断正确的是？",
]
_SELECT_WRONG = [
    "关于{tag}，下列说法错误的是？",
    "以下关于{tag}的表述，不正确的一项是？",
    "在{tag}相关表述中，错误的是？",
    "下列对于{tag}的描述，不符合事实的是？",
    "就{tag}而言，下面哪个说法是错的？",
    "下列关于{tag}的说法，哪一个是错误的？",
    "从{tag}的角度看，以下表述不正确的是？",
    "针对{tag}，不正确的描述是？",
    "考察{tag}知识点，下列说法错误的是？",
    "关于{tag}的概念，以下判断错误的是？",
]
_MULTI = [
    "关于{tag}，下列说法正确的有哪些？",
    "以下哪些关于{tag}的表述是正确的？",
    "下列关于{tag}的描述，正确的包括哪些？",
    "就{tag}而言，下面哪些说法是对的？",
    "从{tag}的角度看，正确的表述有哪些？",
    "针对{tag}，以下哪些描述符合事实？",
    "考察{tag}知识点，正确的选项包括？",
    "关于{tag}的要点，以下哪些说法成立？",
]
def _dedup_facts(facts: list[Fact]) -> list[Fact]:
    seen = set()
    out = []
    for f in facts:
        if f[1] in seen:
            continue
        seen.add(f[1])
        out.append(f)
    return out


def _options_for_single(correct: str, wrong: str, pool: list[Fact], rng: random.Random) -> dict[str, str]:
    others = [w[2] for w in pool if w[1] != correct and w[2] != correct]
    rng.shuffle(others)
    picks = []
    for o in others:
        if o != wrong and o not in picks:
            picks.append(o)
        if len(picks) >= 2:
            break
    while len(picks) < 2:
        picks.append("以上说法均不准确")
    items = [correct, wrong, picks[0], picks[1]]
    rng.shuffle(items)
    return dict(zip("ABCD", items))


def _options_for_wrong(wrong: str, correct: str, pool: list[Fact], rng: random.Random) -> dict[str, str]:
    others = [t[1] for t in pool if t[1] != correct and t[1] != wrong]
    rng.shuffle(others)
    picks = []
    for o in others:
        if o not in picks:
            picks.append(o)
        if len(picks) >= 2:
            break
    while len(picks) < 2:
        picks.append("以上说法均正确")
    items = [wrong, correct, picks[0], picks[1]]
    rng.shuffle(items)
    return dict(zip("ABCD", items))


def _letter_of(options: dict[str, str], text: str) -> str:
    for k, v in options.items():
        if v == text:
            return k
    return "A"


def _options_for_multi(corrects: list[str], pool: list[Fact], rng: random.Random) -> tuple[dict[str, str], list[str]]:
    wrongs = [w[2] for w in pool if w[2] not in corrects]
    rng.shuffle(wrongs)
    n_wrong = min(len(wrongs), max(1, 4 - len(corrects)))
    items = list(corrects) + wrongs[:n_wrong]
    while len(items) < 4:
        items.append("以上说法均不准确" if len(items) % 2 else "无法判断")
    rng.shuffle(items)
    options = dict(zip("ABCD", items[:4]))
    answer = sorted(_letter_of(options, c) for c in corrects if c in options.values())
    if len(answer) < 2:
        answer = [k for k, v in options.items() if v in corrects][:2]
    return options, sorted(set(answer))


def generate_for_domain(*, vendor: str, domain_id: int, domain_name: str,
                        per_domain: int = 50) -> list[dict]:
    facts = _dedup_facts(facts_for_domain(vendor, domain_name))
    if not facts:
        raise RuntimeError(f"知识域 {domain_id} {domain_name} 没有可用事实")
    rng = random.Random(domain_id * 100003 + 17)
    rng.shuffle(facts)
    questions: list[dict] = []
    seen_q = set()

    def add(q: dict) -> bool:
        if q["question"] in seen_q:
            return False
        seen_q.add(q["question"])
        questions.append(q)
        return True

    n = len(facts)
    # 只保留两类题型：单选（选正确 / 选错误）+ 多选，不再生成判断题。
    # 枚举全部 (题型, 事实, 模板) 组合后打乱，最大化题干组合空间，
    # 避免用同一个 idx 取模造成题型/事实/模板三者耦合、组合过早耗尽。
    kinds = ("correct", "wrong", "multi")
    tpl_counts = {
        "correct": len(_SELECT_CORRECT),
        "wrong": len(_SELECT_WRONG),
        "multi": len(_MULTI),
    }
    candidates = [
        (kind, fi, ti)
        for kind in kinds
        for fi in range(n)
        for ti in range(tpl_counts[kind])
    ]
    rng.shuffle(candidates)

    for kind, fi, ti in candidates:
        if len(questions) >= per_domain:
            break
        tag, true_stmt, false_stmt, why = facts[fi]
        if kind == "correct":
            opts = _options_for_single(true_stmt, false_stmt, facts, rng)
            q = {
                "type": "single",
                "question": _SELECT_CORRECT[ti].format(tag=tag),
                "options": opts,
                "answer": [_letter_of(opts, true_stmt)],
                "explanation": f"正确答案：{true_stmt}。错误说法：{false_stmt}。要点：{why}。",
                "difficulty": rng.choice(["简单", "中等", "中等"]),
                "syllabus_node_id": None,
                "tag": tag,
            }
        elif kind == "wrong":
            opts = _options_for_wrong(false_stmt, true_stmt, facts, rng)
            q = {
                "type": "single",
                "question": _SELECT_WRONG[ti].format(tag=tag),
                "options": opts,
                "answer": [_letter_of(opts, false_stmt)],
                "explanation": f"错误说法：{false_stmt}。正确表述：{true_stmt}。要点：{why}。",
                "difficulty": rng.choice(["中等", "中等", "困难"]),
                "syllabus_node_id": None,
                "tag": tag,
            }
        else:
            partner = facts[(fi + 3) % n]
            corrects = [true_stmt, partner[1]]
            if len(set(corrects)) < 2:
                continue
            opts, ans = _options_for_multi(corrects, facts, rng)
            if len(ans) < 2:
                continue
            q = {
                "type": "multiple",
                "question": _MULTI[ti].format(tag=f"{tag}及相关要点"),
                "options": opts,
                "answer": ans,
                "explanation": f"正确项：{'；'.join(corrects)}。要点：{why}。",
                "difficulty": "中等",
                "syllabus_node_id": None,
                "tag": tag,
            }
        add(q)

    if len(questions) < per_domain:
        raise RuntimeError(
            f"知识域 {domain_name} 生成失败：题干去重后仅得 {len(questions)} 题，"
            f"不足 {per_domain} 题（事实数 {n}）"
        )

    return questions[:per_domain]


def build(out_path: Path, per_domain: int) -> dict:
    conn = db.get_conn()
    rows = conn.execute(
        "SELECT c.vendor_slug, c.cert_name, c.path_slug AS cert_path, "
        "s.id AS syllabus_id, d.id AS domain_id, d.name AS domain_name, d.sort_order "
        "FROM syllabus_domains d "
        "JOIN cert_syllabi s ON s.id = d.syllabus_id "
        "JOIN cert_categories c ON c.id = s.category_id "
        "ORDER BY s.id, d.sort_order, d.id"
    ).fetchall()
    nodes = conn.execute("SELECT id, domain_id, quota FROM syllabus_nodes ORDER BY domain_id, sort_order, id").fetchall()
    nodes_by_domain: dict[int, list[dict]] = {}
    for node in nodes:
        nodes_by_domain.setdefault(int(node["domain_id"]), []).append(dict(node))

    certs: dict[int, dict] = {}
    total_questions = 0
    for r in rows:
        sid = int(r["syllabus_id"])
        cert = certs.setdefault(sid, {
            "syllabus_id": sid,
            "cert_name": r["cert_name"],
            "cert_path": r["cert_path"],
            "vendor_slug": r["vendor_slug"],
            "domains": [],
        })
        qs = generate_for_domain(
            vendor=r["vendor_slug"],
            domain_id=int(r["domain_id"]),
            domain_name=r["domain_name"],
            per_domain=per_domain,
        )
        dnodes = nodes_by_domain.get(int(r["domain_id"]), [])
        # 题量在域内各节点间轮询分配，节点不足时全部挂到第一个节点
        if dnodes:
            for i, q in enumerate(qs):
                q["syllabus_node_id"] = int(dnodes[i % len(dnodes)]["id"])
        cert["domains"].append({
            "domain_id": int(r["domain_id"]),
            "domain_name": r["domain_name"],
            "questions": qs,
        })
        total_questions += len(qs)

    payload = {
        "per_domain": per_domain,
        "domain_count": len(rows),
        "cert_count": len(certs),
        "total_questions": total_questions,
        "certs": list(certs.values()),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    return payload


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--per-domain", type=int, default=50)
    args = ap.parse_args()
    payload = build(args.out, args.per_domain)
    print(f"生成完成：{payload['cert_count']} 个认证 / {payload['domain_count']} 个知识域 / "
          f"{payload['total_questions']} 道题 -> {args.out}")


if __name__ == "__main__":
    main()
