"""为已关联大纲的题库题目批量补挂知识点（v1.2 迁移辅助工具）。

扫描「已发布 + 已关联大纲」题库中尚未挂载知识点的 active 题，按题干与
知识点名称 / 考核要点的关键词重合度推荐候选节点。默认只输出报告；
确认报告可信后再加 ``--apply`` 写库。低置信度题目会列入 unmatched 清单，
可用管理端「考试大纲 → 管理挂题」人工处理。

用法（容器内 / 项目根目录）::

    python tools/backfill_syllabus_nodes.py
    python tools/backfill_syllabus_nodes.py --apply --min-score 2.0
    python tools/backfill_syllabus_nodes.py --only huawei/datacom/hcia --limit 20
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
if str(PROJECT) not in sys.path:
    sys.path.insert(0, str(PROJECT))

import models  # noqa: E402
import syllabus  # noqa: E402

_WORD_RE = re.compile(r"[\u4e00-\u9fff]{2,}|[A-Za-z][A-Za-z0-9+#.\-]{1,}")


def keywords_of(node: dict) -> list[str]:
    """节点名称 + 考核要点中提取去重关键词，长词优先。"""
    text = " ".join([node["name"] or "", node["points"] or ""])
    words = [w for w in _WORD_RE.findall(text) if len(w) >= 2]
    seen: set[str] = set()
    result: list[str] = []
    for word in sorted(set(words), key=lambda w: (-len(w), w)):
        if any(word in kept for kept in seen):
            continue
        seen.add(word)
        result.append(word)
    return result[:14]


def score_question(question: str, node: dict, keywords: list[str]) -> tuple[float, int]:
    stem = re.sub(r"\s+", "", question or "")
    score = 0.0
    hits = 0
    for word in keywords:
        if word in stem:
            hits += 1
            score += min(len(word), 8) / 8.0
    return score, hits


def collect(only: str = "", limit: int = 0, min_score: float = 1.5) -> dict:
    conn = models.get_conn()
    try:
        conditions = [
            "b.status = 'published'",
            "b.bank_mode = 'exam'",
            "b.syllabus_id IS NOT NULL",
            "q.status = 'active'",
            "(q.syllabus_node_id IS NULL OR q.syllabus_node_id = 0)",
        ]
        params: list = []
        if only:
            conditions.append("b.cert_path LIKE ?")
            params.append(f"%{only.strip('/')}%")
        sql = (
            "SELECT q.id AS question_id, q.question, q.bank_id, b.syllabus_id, "
            "b.cert_path, b.name AS bank_name "
            "FROM bank_questions q JOIN question_banks b ON b.id = q.bank_id "
            "WHERE " + " AND ".join(conditions) + " ORDER BY b.cert_path, q.id"
        )
        if limit:
            sql += " LIMIT ?"
            params.append(int(limit))
        rows = [dict(r) for r in conn.execute(sql, tuple(params)).fetchall()]
    finally:
        conn.close()

    nodes_by_syllabus: dict[int, list[dict]] = {}
    result = {
        "scanned": len(rows), "matched": 0, "low_confidence": 0,
        "suggestions": [], "unmatched": [], "by_bank": defaultdict(int),
    }
    for row in rows:
        sid = int(row["syllabus_id"] or 0)
        if sid not in nodes_by_syllabus:
            detail = syllabus.get_detail(sid)
            nodes_by_syllabus[sid] = [
                {"id": int(n["id"]), "code": n["code"], "name": n["name"],
                 "points": n["points"], "quota": int(n["quota"] or 0),
                 "keywords": keywords_of(n)}
                for domain in detail["domains"] for n in domain["nodes"]
            ]
        best = None
        for node in nodes_by_syllabus[sid]:
            score, hits = score_question(row["question"], node, node["keywords"])
            if hits < 2 or score < min_score:
                continue
            if best is None or (score, node["quota"]) > (best[0], best[1]["quota"]):
                best = (score, node, hits)
        if best is None:
            result["low_confidence"] += 1
            result["unmatched"].append({
                "question_id": row["question_id"],
                "cert_path": row["cert_path"],
                "bank": row["bank_name"],
                "question": (row["question"] or "")[:80],
            })
            continue
        score, node, hits = best
        result["matched"] += 1
        result["by_bank"][row["bank_name"]] += 1
        result["suggestions"].append({
            "question_id": row["question_id"],
            "node_id": node["id"],
            "node_code": node["code"],
            "node_name": node["name"],
            "cert_path": row["cert_path"],
            "bank": row["bank_name"],
            "score": round(score, 2),
            "keywords_hit": hits,
            "question": (row["question"] or "")[:60],
        })
    result["by_bank"] = dict(result["by_bank"])
    return result


def apply_suggestions(suggestions: list[dict]) -> int:
    """按「大纲 + 知识点」分组写库；每题的实际归属从题库反查，避免跨认证误挂。"""
    by_syllabus: dict[tuple[int, int], list[int]] = defaultdict(list)
    conn = models.get_conn()
    try:
        for item in suggestions:
            row = conn.execute(
                "SELECT b.syllabus_id FROM bank_questions q "
                "JOIN question_banks b ON b.id = q.bank_id WHERE q.id = ?",
                (int(item["question_id"]),),
            ).fetchone()
            if row and row["syllabus_id"]:
                by_syllabus[(int(row["syllabus_id"]), int(item["node_id"]))].append(
                    int(item["question_id"]))
    finally:
        conn.close()
    written = 0
    for (sid, node_id), ids in by_syllabus.items():
        syllabus.bind_questions(sid, ids, node_id=node_id, operator="system:backfill")
        written += len(ids)
    return written


def main() -> int:
    ap = argparse.ArgumentParser(description="按关键词为大纲题库题目补挂知识点")
    ap.add_argument("--dry-run", action="store_true", help="只输出建议（默认行为）")
    ap.add_argument("--apply", action="store_true", help="按建议写库（需人工确认报告后使用）")
    ap.add_argument("--only", default="", help="仅处理指定认证路径关键字")
    ap.add_argument("--limit", type=int, default=0, help="最多扫描多少道题（0 为不限）")
    ap.add_argument("--min-score", type=float, default=1.5, help="最低置信分，默认 1.5")
    args = ap.parse_args()

    result = collect(only=args.only, limit=args.limit, min_score=args.min_score)
    written = 0
    if args.apply and not args.dry_run:
        written = apply_suggestions(result["suggestions"])
    summary = {
        "scanned": result["scanned"],
        "matched": result["matched"],
        "low_confidence": result["low_confidence"],
        "written": written,
        "mode": "apply" if args.apply and not args.dry_run else "dry-run",
        "by_bank": result["by_bank"],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print("\n前 20 条建议：")
    for item in result["suggestions"][:20]:
        print(f"  #{item['question_id']} -> {item['node_id']} {item['node_code']} "
              f"{item['node_name']} (score={item['score']}) {item['question']}")
    print(f"\n未匹配 {len(result['unmatched'])} 题（前 20 条）：")
    for item in result["unmatched"][:20]:
        print(f"  #{item['question_id']} [{item['cert_path']}] {item['question']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
