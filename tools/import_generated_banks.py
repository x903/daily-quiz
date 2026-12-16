"""把 data/generated_banks/ 下按分类生成的题库 Markdown 校验并导入当前数据库。

文件名约定：``path_slug`` 的 ``/`` 替换为 ``__``，例如::

    aliyun__aca.md          -> cert_categories.path_slug = 'aliyun/aca'
    interview__linux.md     -> cert_categories.path_slug = 'interview/linux'

题库名称取文件首行一级标题（``# 题库名``）。相同题库名重复执行是幂等的：
``practice_bank`` 会替换同分类下由 ``system:import`` 创建的同名题库。

v1.2 知识点挂载：若题目块中出现 ``知识点编码：D3-02`` / ``node_code: D3-02``
或题干内 ``[D3-02]``，导入后会自动把该题挂到该认证现行大纲的对应知识点；
编码须属于现行大纲，否则只记入报告的 ``node_errors``，不影响题目导入。

用法（容器内）::

    python /tmp/import_generated_banks.py /tmp/generated --dry-run
    python /tmp/import_generated_banks.py /tmp/generated
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
if str(PROJECT) not in sys.path:
    sys.path.insert(0, str(PROJECT))

import bank  # noqa: E402
import parser  # noqa: E402
import practice_bank  # noqa: E402
import syllabus  # noqa: E402

EXPECTED_TOTAL = 20
EXPECTED_SINGLE = 12
EXPECTED_MULTIPLE = 8

_NODE_CODE_RE = re.compile(r"(?:知识点编码|node_code|nodeCode)\s*[:：]\s*(D\d+\s*-\s*\d{1,3})", re.I)
_NODE_TAG_RE = re.compile(r"\[(D\d+\s*-\s*\d{1,3})\]")
_Q_HEAD_RE = re.compile(r"^\*\*(\d+)[.．、]\*\*\s*(.+)$")


def _norm_code(raw: str) -> str:
    code = re.sub(r"\s+", "", raw).upper()
    prefix, _, number = code.partition("-")
    return f"{prefix}-{int(number):02d}" if number.isdigit() else code


def extract_node_codes(text: str) -> list[tuple[str, str]]:
    """按题目顺序返回 ``[(知识点编码, 题干开头)]``，兼容三种生成标注。"""
    found: list[list[str]] = []
    for line in text.splitlines():
        line = line.strip()
        head = _Q_HEAD_RE.match(line)
        if head:
            found.append(["", head.group(2).strip()])
            continue
        if not found:
            continue
        hit = _NODE_CODE_RE.search(line) or _NODE_TAG_RE.search(line)
        if hit:
            found[-1][0] = _norm_code(hit.group(1))
    return [(code, stem) for code, stem in found if code]


def bind_generated_nodes(bank_id: int, category: dict, text: str, errors: list[str]) -> int:
    """把带知识点编码的题目挂到现行大纲的对应节点，返回挂载题数。"""
    codes = extract_node_codes(text)
    if not codes:
        return 0
    current = syllabus.current_syllabus(int(category["id"]))
    if not current:
        errors.append(f"{category['path_slug']} 没有现行大纲，跳过 {len(codes)} 处知识点挂载")
        return 0
    sid = int(current["id"])
    code_map = {n["code"]: int(n["id"])
                for domain in current["domains"] for n in domain["nodes"]}
    questions = practice_bank.list_questions(int(bank_id))
    by_node: dict[int, list[int]] = {}
    for index, (code, stem) in enumerate(codes):
        node_id = code_map.get(code)
        if not node_id:
            errors.append(f"{code} 不属于现行大纲 {current['version']}")
            continue
        key = re.sub(r"\s+", "", stem)[:20]
        hit = next((q for q in questions
                    if key and key in re.sub(r"\s+", "", q["question"] or "")[:60]), None)
        if hit is None and len(codes) == len(questions) and index < len(questions):
            hit = questions[index]  # 题干格式变化时的顺序兜底
        if hit is None:
            errors.append(f"{code} 未找到对应题目：{stem[:24]}")
            continue
        by_node.setdefault(node_id, []).append(int(hit["id"]))
    for node_id, ids in by_node.items():
        syllabus.bind_questions(sid, ids, node_id=node_id, operator="system:import")
    syllabus.invalidate_stats(sid)
    return sum(len(ids) for ids in by_node.values())


def title_of(text: str, fallback: str) -> str:
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("# ") and not s.startswith("## "):
            return s[2:].strip()
    return fallback


def validate_file(path: Path, text: str) -> tuple[str, dict | None, list[str], dict]:
    rel = path.stem.replace("__", "/")
    category = bank.get_category_by_path(rel)
    errors: list[str] = []
    info: dict = {"path": rel, "mode": "interview" if rel.startswith("interview/") else "exam"}
    if not category:
        return rel, None, ["分类不存在"], info
    if rel.startswith("interview/"):
        result = parser.parse_interview_markdown(text)
        if result.error:
            errors.append(result.error)
        if result.failed:
            errors.append(f"解析失败 {len(result.failed)} 题：{result.failed[:2]}")
        count = len(result.questions)
        info.update(total=count, single=0, multiple=0, open=count,
                    direction=result.direction_slug or "")
        if count != EXPECTED_TOTAL:
            errors.append(f"题数 {count} != {EXPECTED_TOTAL}")
        slug = rel.split("/", 1)[1]
        if result.direction_slug and result.direction_slug != slug:
            errors.append(f"方向不一致：{result.direction_slug} != {slug}")
        if result.direction_slug != slug:
            errors.append(f"方向标题缺失或不匹配：需要 {slug}")
        for q in result.questions:
            if not (q.answer_md or "").strip():
                errors.append(f"题目缺参考答案：{q.question[:30]}")
            if not q.key_points:
                errors.append(f"题目缺关键点：{q.question[:30]}")
            if not q.follow_ups:
                errors.append(f"题目缺追问：{q.question[:30]}")
        return rel, category, errors, info

    result = parser.parse_markdown(text)
    if result.failed:
        errors.append(f"解析失败 {len(result.failed)} 题：{result.failed[:2]}")
    qs = [q for si in sorted(result.sets) for q in result.sets[si]]
    singles = sum(1 for q in qs if q.q_type == "single")
    multiples = sum(1 for q in qs if q.q_type == "multiple")
    info.update(total=len(qs), single=singles, multiple=multiples, open=0)
    if len(qs) != EXPECTED_TOTAL:
        errors.append(f"题数 {len(qs)} != {EXPECTED_TOTAL}")
    if singles != EXPECTED_SINGLE:
        errors.append(f"单选题 {singles} != {EXPECTED_SINGLE}")
    if multiples != EXPECTED_MULTIPLE:
        errors.append(f"多选题 {multiples} != {EXPECTED_MULTIPLE}")
    for q in qs:
        if q.q_type not in ("single", "multiple"):
            errors.append(f"不支持的题型：{q.q_type}")
        if len(q.options) != 4:
            errors.append(f"选项数 {len(q.options)} != 4：{q.question[:30]}")
        answer = sorted(q.answer or [])
        if q.q_type == "single" and len(answer) != 1:
            errors.append(f"单选答案非唯一：{q.question[:30]} -> {answer}")
        if q.q_type == "multiple" and len(answer) < 2:
            errors.append(f"多选答案不足两个：{q.question[:30]} -> {answer}")
        if not (q.explanation or "").strip():
            errors.append(f"缺少解析：{q.question[:30]}")
    return rel, category, errors, info


def main() -> int:
    ap = argparse.ArgumentParser(description="校验并导入按分类生成的题库 Markdown")
    ap.add_argument("directory", nargs="?", default="data/generated_banks")
    ap.add_argument("--dry-run", action="store_true", help="只校验，不写数据库")
    ap.add_argument("--only", default="", help="仅处理指定 path_slug 前缀或文件名关键字")
    args = ap.parse_args()

    folder = Path(args.directory)
    files = sorted(p for p in folder.glob("*.md") if p.is_file())
    if args.only:
        files = [p for p in files if args.only in p.stem or args.only in p.read_text(encoding="utf-8")]

    report = {"files": len(files), "valid": 0, "invalid": 0, "imported": 0,
              "failed": [], "results": []}
    for path in files:
        text = path.read_text(encoding="utf-8")
        rel, category, errors, info = validate_file(path, text)
        item = {"file": path.name, "path": rel, "errors": errors, **info}
        if errors:
            report["invalid"] += 1
            report["failed"].append(item)
            print(f"[x] {rel}: {'；'.join(errors[:3])}")
            continue
        report["valid"] += 1
        if args.dry_run:
            print(f"[ok] {rel}: {info}")
            report["results"].append(item)
            continue
        name = title_of(text, category["cert_name"])
        if info["mode"] == "interview":
            result = practice_bank.import_interview_as_bank(category, text, filename=name)
        else:
            result = practice_bank.import_paper_as_bank(category, text, filename=name)
        ok = bool(result.get("created")) and not result.get("failed") and not result.get("publish_errors")
        bank_row = result.get("bank") or {}
        item.update(name=name, created=bool(result.get("created")),
                    inserted=result.get("inserted", 0),
                    publish_errors=result.get("publish_errors") or [],
                    reason=result.get("reason", ""),
                    bank_id=bank_row.get("id"),
                    bank_status=bank_row.get("status", ""))
        if ok:
            report["imported"] += 1
            print(f"[+] {rel}: 导入 {item['inserted']} 题 -> bank#{item['bank_id']} ({item['bank_status']})")
            if info["mode"] == "exam":
                node_errors: list[str] = []
                try:
                    bound = bind_generated_nodes(int(item["bank_id"]), category, text, node_errors)
                except Exception as exc:  # noqa: BLE001 - 知识点挂载失败不影响题目导入
                    bound = 0
                    node_errors.append(str(exc))
                item["node_bound"] = bound
                if node_errors:
                    item["node_errors"] = node_errors
                if bound:
                    print(f"    挂知识点 {bound} 题" +
                          (f"；{len(node_errors)} 处需人工复核" if node_errors else ""))
        else:
            report["failed"].append(item)
            print(f"[!] {rel}: 导入异常 created={item['created']} inserted={item['inserted']} "
                  f"failed={result.get('failed')} publish={item['publish_errors']} reason={item['reason']}")
        report["results"].append(item)
    print("SUMMARY " + json.dumps({k: report[k] for k in ("files", "valid", "invalid", "imported")},
                                  ensure_ascii=False))
    if report["failed"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
