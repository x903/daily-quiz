"""把生成的按大纲分类题库写入数据库（默认 Docker MySQL）。

用法：
    # 目标为网站正在使用的 MySQL：在 web 容器内执行
    docker compose exec -T web python tools/load_syllabus_banks.py
    # 目标为本地 SQLite
    python tools/load_syllabus_banks.py

行为：
- 每个认证创建一个独立题库，slug = syllabus-grid-{syllabus_id}，状态 published，
  bank_mode=exam，作为该认证大纲练习的主题库。
- 幂等：重复执行会先清空该题库的题目再重新写入，不触碰既有模拟卷题库。
- 题目挂载到 syllabus_node_id，来源为 data/syllabus_banks.json。
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

import db

DEFAULT_DATA = BASE_DIR / "data" / "syllabus_banks.json"
BANK_SLUG_PREFIX = "syllabus-grid-"


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _slug(syllabus_id: int) -> str:
    return f"{BANK_SLUG_PREFIX}{syllabus_id}"


def load(data_path: Path, dry_run: bool = False) -> dict:
    payload = json.loads(data_path.read_text(encoding="utf-8"))
    conn = db.get_conn()
    stats = {"certs": 0, "domains": 0, "questions": 0, "created_banks": 0, "reused_banks": 0}
    now = _now()

    for index, cert in enumerate(payload["certs"], 1):
        stats["certs"] += 1
        sid = int(cert["syllabus_id"])
        slug = _slug(sid)
        names = [d["domain_name"] for d in cert["domains"]]
        total = sum(len(d["questions"]) for d in cert["domains"])
        single = sum(1 for d in cert["domains"] for q in d["questions"] if q["type"] == "single")
        multiple = total - single
        name = f"{cert['cert_name']} · 大纲分类题库"
        description = f"按 {len(names)} 个大纲知识域分类，每域 50 题，共 {total} 题（事实驱动生成，供本地测试）"

        bank = conn.execute("SELECT id FROM question_banks WHERE slug = ?", (slug,)).fetchone()
        if dry_run:
            stats["domains"] += len(cert["domains"])
            stats["questions"] += total
            continue

        if bank:
            bank_id = int(bank["id"])
            stats["reused_banks"] += 1
            conn.execute(
                "UPDATE question_banks SET name=?, total_questions=?, single_count=?, multiple_count=?, "
                "description=?, status='published', updated_at=? WHERE id=?",
                (name, total, single, multiple, description, now, bank_id),
            )
            conn.execute("DELETE FROM bank_questions WHERE bank_id = ?", (bank_id,))
        else:
            cur = conn.execute(
                "INSERT INTO question_banks (slug, name, vendor_slug, vendor_name, cert_path, cert_name, "
                "category_id, syllabus_id, bank_mode, level_tag, difficulty, description, rule_code, rule_name, "
                "total_questions, single_count, multiple_count, score_per_question, total_score, pass_score, "
                "duration_minutes, status, sort_order, created_by, created_at, updated_at, published_at) "
                "SELECT ?, ?, c.vendor_slug, c.vendor_name, c.path_slug, c.cert_name, c.id, s.id, "
                "'exam', '基础', '中等', ?, 'custom', '大纲分类练习', ?, ?, ?, 1, ?, 80, 120, "
                "'published', 0, 'system', ?, ?, ? "
                "FROM cert_syllabi s JOIN cert_categories c ON c.id = s.category_id WHERE s.id = ?",
                (slug, name, description, total, single, multiple, total, now, now, now, sid),
            )
            bank_id = int(cur.lastrowid)
            stats["created_banks"] += 1

        for dom in cert["domains"]:
            for q in dom["questions"]:
                conn.execute(
                    "INSERT INTO bank_questions (bank_id, syllabus_node_id, type, question, options, answer, "
                    "explanation, difficulty, sort_order, status, answer_md, key_points, follow_ups, "
                    "created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', '', '[]', '[]', ?, ?)",
                    (
                        bank_id, int(q["syllabus_node_id"]), q["type"], q["question"],
                        json.dumps(q["options"], ensure_ascii=False),
                        json.dumps(q["answer"], ensure_ascii=False),
                        q["explanation"], q["difficulty"], 0, now, now,
                    ),
                )
            stats["domains"] += 1
            stats["questions"] += len(dom["questions"])

    if not dry_run:
        conn.commit()
        # 清理大纲统计缓存，确保页面立刻反映新题量
        try:
            import syllabus
            syllabus.invalidate_stats()
        except Exception as exc:  # noqa: BLE001
            print(f"[warn] 清理统计缓存失败：{exc}")
    conn.close()
    return stats


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=DEFAULT_DATA)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    stats = load(args.data, args.dry_run)
    print(f"[{db.backend()}] {stats}")


if __name__ == "__main__":
    main()
