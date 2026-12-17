"""认证考试大纲（v1.2）：数据读取、统计、按大纲组卷、发布校验与后台管理。

模块边界
--------
- **大纲主表** ``cert_syllabi``：某认证的某个考纲版本（draft / published / retired），
  同一分类下版本号唯一，发布事务保证同一认证同时只有一条现行大纲。
- **知识域 / 知识点** ``syllabus_domains`` / ``syllabus_nodes``：域权重合计 100，
  末级知识点带配额；题目通过 ``bank_questions.syllabus_node_id`` 挂到知识点。
- **题库绑定** ``question_banks.syllabus_id``：一套大纲可关联多套题库；按大纲组卷
  时以题量最大的已发布关联题库作为主题库（场次 ``bank_id`` 写它）。
- **场次范围** ``bank_practice_sessions.syllabus_id`` / ``scope_json``：记录本次
  组卷请求与 ``applied`` / ``shortfall`` 快照，判分与积分沿用 v1.1 链路。

对外主要函数（供 web_site / practice_bank / admin_api 调用）：
    seed_syllabi(conn)                    幂等播种 40 套种子大纲
    stats(syllabus_id=None)               覆盖度与配额统计（唯一口径，带 Redis 缓存）
    public_syllabus(path, version=None)   公开视图（现行 / 历史版本）
    versions(path)                        版本列表
    practice_options(path)                按大纲练习面板数据
    resolve_scope(scope, cert_path="")    按大纲组卷（解析范围 + 抽题 + scope_json）
    validate_publish(target)              发布校验（硬 / 软）
    publish_syllabus / retire_syllabus / clone_syllabus
    admin_list / get_detail / create_syllabus / save_syllabus / bind_questions
    gaps / export_gaps_csv
"""
from __future__ import annotations

import csv
import io
import json
import logging
import math
import os
import re
import time
from datetime import date, datetime, timedelta
from typing import Any, Iterable, Optional

import db
import models

logger = logging.getLogger(__name__)

STATUS_LABELS = {"draft": "草稿", "published": "已发布", "retired": "已下线", "missing": "未录入"}
SOURCE_LEVEL_LABELS = {"A": "官方大纲", "B": "官方条目整理", "C": "站内整理"}
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
STATS_CACHE_PREFIX = "syllabus:stats:v1:"
STATS_CACHE_ALL = STATS_CACHE_PREFIX + "all"
STATS_CACHE_TTL = 300
REVIEW_VALID_DAYS = 180
COVERAGE_TARGET = 0.9
MAX_BIND_QUESTIONS = 1000


class SyllabusError(Exception):
    """业务异常：由接口层转换成统一 JSON 错误响应。"""

    def __init__(self, message: str, status: int = 400, code: str = "",
                 extra: Optional[dict] = None):
        super().__init__(message)
        self.message = message
        self.status = status
        self.code = code
        self.extra = extra or {}


def _practice_error(message: str, status: int, code: str, extra: Optional[dict] = None):
    """延迟导入 practice_bank.PracticeError，避免模块级循环依赖。"""
    import practice_bank

    return practice_bank.PracticeError(message, status, code, extra)


# ---------------------------------------------------------------------------
# 基础工具
# ---------------------------------------------------------------------------
def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _today() -> str:
    return date.today().isoformat()


def _conn():
    return models.get_conn()


def _int(value, default: int = 0) -> int:
    try:
        if value is None or isinstance(value, bool):
            return default
        return int(float(value))
    except (TypeError, ValueError):
        return default


def _float(value, default: float = 0.0) -> float:
    try:
        if value is None or value == "":
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _str(value, default: str = "") -> str:
    if value is None:
        return default
    return str(value).strip()


def _date_str(value) -> str:
    """把 DB 读出的 date / datetime / None / '' 统一成 YYYY-MM-DD 字符串。"""
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    text = str(value).strip()
    return text[:10] if text else ""


def _date_param(value) -> Optional[str]:
    """写库参数：MySQL DATE 列必须用 NULL 表示空值，SQLite 用空串。"""
    text = _date_str(value)
    if db.backend() == "mysql":
        return text or None
    return text


def _parse_date(value) -> str:
    """校验并规范化日期入参；空值返回 ''；格式不合法抛 400。"""
    text = _date_str(value)
    if not text:
        return ""
    if not DATE_RE.match(text):
        raise SyllabusError("日期格式应为 YYYY-MM-DD", 400, "VALIDATION")
    try:
        datetime.strptime(text, "%Y-%m-%d")
    except ValueError:
        raise SyllabusError("日期不合法：" + text, 400, "VALIDATION")
    return text


def _points_list(points) -> list[str]:
    if not points:
        return []
    out = []
    for line in str(points).splitlines():
        line = line.strip().lstrip("-•·").strip()
        if line:
            out.append(line)
    return out


def _pct(part: int, total: int) -> float:
    return round(part * 100.0 / total, 1) if total else 0.0


def _json_list(raw) -> list:
    if isinstance(raw, list):
        return raw
    try:
        value = json.loads(raw or "[]")
    except (TypeError, ValueError):
        return []
    return value if isinstance(value, list) else []


def _json_dict(raw) -> dict:
    if isinstance(raw, dict):
        return raw
    try:
        value = json.loads(raw or "{}")
    except (TypeError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


def _clean_codes(raw) -> list[str]:
    return [str(code).strip().upper() for code in (raw or []) if str(code).strip()]


# ---------------------------------------------------------------------------
# 统计缓存（Redis 不可用时静默降级为直查）
# ---------------------------------------------------------------------------
_cache_down_until = 0.0


def _redis():
    global _cache_down_until
    url = os.environ.get("REDIS_URL", "").strip()
    if not url:
        return None
    if _cache_down_until and time.time() < _cache_down_until:
        return None
    try:
        import redis

        client = redis.Redis.from_url(url, socket_connect_timeout=1, socket_timeout=1)
        client.ping()
        return client
    except Exception:  # noqa: BLE001 - 缓存不可用不影响主流程
        _cache_down_until = time.time() + 60
        return None


def _cache_get(key: str):
    client = _redis()
    if not client:
        return None
    try:
        raw = client.get(key)
        if raw is None:
            return None
        return json.loads(raw)
    except Exception:  # noqa: BLE001
        return None


def _cache_set(key: str, value) -> None:
    client = _redis()
    if not client:
        return
    try:
        client.setex(key, STATS_CACHE_TTL, json.dumps(value, ensure_ascii=False))
    except Exception:  # noqa: BLE001
        pass


def invalidate_stats(syllabus_id: Optional[int] = None) -> None:
    """发布 / 挂载 / 导入 / 题库发布等写动作后主动清除统计缓存。"""
    client = _redis()
    if not client:
        return
    try:
        keys = {STATS_CACHE_ALL}
        if syllabus_id:
            keys.add(f"{STATS_CACHE_PREFIX}{int(syllabus_id)}")
        else:
            for key in client.scan_iter(STATS_CACHE_PREFIX + "*"):
                keys.add(key.decode("utf-8", "replace") if isinstance(key, bytes) else str(key))
        if keys:
            client.delete(*list(keys))
    except Exception:  # noqa: BLE001
        pass


# ---------------------------------------------------------------------------
# 基础读取
# ---------------------------------------------------------------------------
def _get_syllabus(conn, syllabus_id: int) -> Optional[dict]:
    row = conn.execute(
        "SELECT * FROM cert_syllabi WHERE id = ?", (int(syllabus_id),)
    ).fetchone()
    return dict(row) if row else None


def _current_row(conn, category_id: int, today: Optional[str] = None) -> Optional[dict]:
    today = today or _today()
    # MySQL 的 DATE 列不能与空串比较（严格模式会报 1525）；空值统一由 NULL 表示。
    empty_clause = "" if db.backend() == "mysql" else " OR effective_to = ''"
    row = conn.execute(
        "SELECT * FROM cert_syllabi WHERE category_id = ? AND status = 'published' "
        "AND (effective_to IS NULL" + empty_clause + " OR effective_to >= ?) "
        "ORDER BY effective_from DESC, id DESC LIMIT 1",
        (int(category_id), today),
    ).fetchone()
    return dict(row) if row else None


def _linked_banks(conn, syllabus_id: int) -> list[dict]:
    rows = conn.execute(
        "SELECT b.*, "
        "(SELECT COUNT(*) FROM bank_questions q WHERE q.bank_id = b.id AND q.status = 'active') AS active_count, "
        "(SELECT COUNT(*) FROM bank_questions q WHERE q.bank_id = b.id AND q.status = 'active' "
        " AND q.syllabus_node_id IS NOT NULL) AS bound_count "
        "FROM question_banks b WHERE b.syllabus_id = ? ORDER BY b.id",
        (int(syllabus_id),),
    ).fetchall()
    return [dict(r) for r in rows]


def _theme_bank(conn, syllabus_id: int) -> Optional[dict]:
    """主题库：关联的已发布题库中题量最大的一套。"""
    row = conn.execute(
        "SELECT * FROM question_banks WHERE syllabus_id = ? AND status = 'published' "
        "AND COALESCE(bank_mode, 'exam') = 'exam' "
        "ORDER BY total_questions DESC, id ASC LIMIT 1",
        (int(syllabus_id),),
    ).fetchone()
    return dict(row) if row else None


def _node_counts(conn, syllabus_id: int) -> dict[int, dict]:
    """各知识点已挂载的可用题数（已发布题库 + 有效题）。"""
    rows = conn.execute(
        "SELECT bq.syllabus_node_id AS node_id, COUNT(*) AS total, "
        "SUM(CASE WHEN bq.type = 'single' THEN 1 ELSE 0 END) AS single_count, "
        "SUM(CASE WHEN bq.type = 'multiple' THEN 1 ELSE 0 END) AS multiple_count "
        "FROM bank_questions bq "
        "JOIN question_banks b ON b.id = bq.bank_id "
        "JOIN syllabus_nodes n ON n.id = bq.syllabus_node_id "
        "WHERE b.status = 'published' AND bq.status = 'active' AND n.syllabus_id = ? "
        "GROUP BY bq.syllabus_node_id",
        (int(syllabus_id),),
    ).fetchall()
    out: dict[int, dict] = {}
    for row in rows:
        out[int(row["node_id"])] = {
            "total": _int(row["total"]),
            "single": _int(row["single_count"]),
            "multiple": _int(row["multiple_count"]),
        }
    return out


# ---------------------------------------------------------------------------
# 覆盖度与配额统计（唯一口径）
# ---------------------------------------------------------------------------
_STATS_SQL = """
SELECT s.id AS syllabus_id, s.status AS status,
       COUNT(n.id) AS node_total,
       SUM(CASE WHEN COALESCE(q.cnt, 0) > 0 THEN 1 ELSE 0 END) AS node_covered,
       SUM(n.quota) AS quota_total,
       COALESCE(SUM(q.cnt), 0) AS question_bound,
       SUM(CASE WHEN n.quota > COALESCE(q.cnt, 0)
                THEN n.quota - COALESCE(q.cnt, 0) ELSE 0 END) AS gap_total
FROM cert_syllabi s
JOIN syllabus_nodes n ON n.syllabus_id = s.id
LEFT JOIN (
    SELECT bq.syllabus_node_id, COUNT(*) AS cnt
    FROM bank_questions bq
    JOIN question_banks b ON b.id = bq.bank_id
    WHERE b.status = 'published' AND bq.status = 'active'
      AND bq.syllabus_node_id IS NOT NULL
    GROUP BY bq.syllabus_node_id
) q ON q.syllabus_node_id = n.id
"""


def _shape_stats(row: Optional[dict], syllabus_id: int = 0) -> dict:
    if not row:
        return {
            "syllabus_id": int(syllabus_id), "node_total": 0, "node_covered": 0,
            "quota_total": 0, "question_bound": 0, "gap_total": 0,
            "coverage_pct": 0.0, "quota_pct": 0.0,
            "over_quota": False, "unbound_questions": 0,
        }
    node_total = _int(row["node_total"])
    node_covered = _int(row["node_covered"])
    quota_total = _int(row["quota_total"])
    question_bound = _int(row["question_bound"])
    gap_total = _int(row["gap_total"])
    return {
        "syllabus_id": _int(row["syllabus_id"] or syllabus_id),
        "node_total": node_total,
        "node_covered": node_covered,
        "quota_total": quota_total,
        "question_bound": question_bound,
        "gap_total": gap_total,
        "coverage_pct": _pct(node_covered, node_total),
        "quota_pct": _pct(question_bound, quota_total),
        "over_quota": quota_total > 0 and question_bound > quota_total,
        "unbound_questions": 0,
    }


def _unbound_count(conn, syllabus_id: int) -> int:
    row = conn.execute(
        "SELECT COUNT(*) AS c FROM bank_questions bq "
        "JOIN question_banks b ON b.id = bq.bank_id "
        "WHERE b.syllabus_id = ? AND b.status = 'published' AND bq.status = 'active' "
        "AND COALESCE(b.bank_mode, 'exam') = 'exam' AND bq.syllabus_node_id IS NULL",
        (int(syllabus_id),),
    ).fetchone()
    return _int(row["c"]) if row else 0


def _stats_map(conn, *, published_only: bool = False) -> dict[int, dict]:
    sql = _STATS_SQL
    if published_only:
        sql += " WHERE s.status = 'published'"
    sql += " GROUP BY s.id, s.status"
    rows = conn.execute(sql).fetchall()
    out: dict[int, dict] = {}
    for row in rows:
        item = _shape_stats(dict(row))
        out[item["syllabus_id"]] = item
    return out


def _stats_one(conn, syllabus_id: int) -> dict:
    row = conn.execute(
        _STATS_SQL + " WHERE s.id = ? GROUP BY s.id, s.status", (int(syllabus_id),)
    ).fetchone()
    item = _shape_stats(dict(row) if row else None, syllabus_id)
    item["unbound_questions"] = _unbound_count(conn, syllabus_id)
    return item


def stats(syllabus_id: Optional[int] = None, conn=None) -> dict:
    """覆盖度与配额统计。

    - ``syllabus_id`` 给定：返回该大纲的统计字典（含未挂载题数）；
    - 不传：返回所有 ``published`` 大纲的映射 ``{syllabus_id: stats}``。
    结果按 5 分钟缓存（Redis），写操作后由 ``invalidate_stats`` 主动清除。
    """
    if syllabus_id is not None:
        sid = int(syllabus_id)
        cached = _cache_get(f"{STATS_CACHE_PREFIX}{sid}")
        if isinstance(cached, dict):
            return cached
        own = conn is None
        conn = conn or _conn()
        try:
            data = _stats_one(conn, sid)
        finally:
            if own:
                conn.close()
        _cache_set(f"{STATS_CACHE_PREFIX}{sid}", data)
        return data

    cached = _cache_get(STATS_CACHE_ALL)
    if isinstance(cached, dict):
        out: dict[int, dict] = {}
        for key, value in cached.items():
            try:
                out[int(key)] = value
            except (TypeError, ValueError):
                continue
        return out
    own = conn is None
    conn = conn or _conn()
    try:
        data = _stats_map(conn, published_only=True)
    finally:
        if own:
            conn.close()
    _cache_set(STATS_CACHE_ALL, {str(k): v for k, v in data.items()})
    return data


# ---------------------------------------------------------------------------
# 种子：40 套大纲、题库绑定、存量题挂载
# ---------------------------------------------------------------------------
def _node_order(conn, syllabus_id: int) -> list[int]:
    rows = conn.execute(
        "SELECT n.id FROM syllabus_nodes n JOIN syllabus_domains d ON d.id = n.domain_id "
        "WHERE n.syllabus_id = ? ORDER BY d.sort_order, d.id, n.sort_order, n.id",
        (int(syllabus_id),),
    ).fetchall()
    return [int(r["id"]) for r in rows]


def _seed_bind_and_backfill(conn, syllabus_id: int, category_id: int, path: str) -> None:
    """新播种的大纲：绑定同分类已发布题库，并把存量题轮流挂到知识点（覆盖优先）。"""
    banks = conn.execute(
        "SELECT id FROM question_banks WHERE status = 'published' "
        "AND COALESCE(bank_mode, 'exam') = 'exam' AND syllabus_id IS NULL "
        "AND (category_id = ? OR cert_path = ?) ORDER BY id",
        (int(category_id), path),
    ).fetchall()
    for bank in banks:
        conn.execute(
            "UPDATE question_banks SET syllabus_id = ? WHERE id = ?",
            (int(syllabus_id), int(bank["id"])),
        )

    questions = conn.execute(
        "SELECT bq.id FROM bank_questions bq JOIN question_banks b ON b.id = bq.bank_id "
        "WHERE b.syllabus_id = ? AND b.status = 'published' "
        "AND COALESCE(b.bank_mode, 'exam') = 'exam' "
        "AND bq.status = 'active' AND bq.syllabus_node_id IS NULL "
        "AND bq.type IN ('single', 'multiple') "
        "ORDER BY bq.bank_id, bq.sort_order, bq.id",
        (int(syllabus_id),),
    ).fetchall()
    node_ids = _node_order(conn, syllabus_id)
    if not questions or not node_ids:
        return
    for index, question in enumerate(questions):
        node_id = node_ids[index % len(node_ids)]
        conn.execute(
            "UPDATE bank_questions SET syllabus_node_id = ? WHERE id = ?",
            (node_id, int(question["id"])),
        )


def seed_syllabi(conn) -> None:
    """幂等播种 40 套大纲：已存在的 (category_id, version) 直接跳过。

    只有「本次新建」的大纲才会绑定题库与回填题目，因此管理员后续主动解绑的
    题目不会在下次重启时被重新挂上。
    """
    try:
        import syllabus_seed
    except Exception:  # noqa: BLE001 - 没有种子文件时静默跳过
        return

    cats = {
        row["path_slug"]: dict(row)
        for row in conn.execute("SELECT * FROM cert_categories").fetchall()
    }
    now = _now()
    for item in syllabus_seed.SYLLABI:
        category = cats.get(item["path"])
        if not category:
            continue
        exists = conn.execute(
            "SELECT id FROM cert_syllabi WHERE category_id = ? AND version = ?",
            (int(category["id"]), item["version"]),
        ).fetchone()
        if exists:
            continue
        cur = conn.execute(
            "INSERT INTO cert_syllabi (category_id, exam_code, version, effective_from, "
            "effective_to, duration_minutes, total_questions, single_count, multiple_count, "
            "total_score, pass_score, source_level, source_url, checked_at, checked_by, "
            "status, notes, created_by, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                int(category["id"]), item["exam_code"], item["version"],
                _date_param(item["checked_at"]), _date_param(""), item["duration_minutes"],
                item["total_questions"], item["single_count"], item["multiple_count"],
                item["total_questions"], item["pass_score"], item["source_level"],
                item["source_url"], _date_param(item["checked_at"]), "system:seed",
                "published", item.get("notes") or "", "system:seed", now, now,
            ),
        )
        syllabus_id = int(cur.lastrowid)
        for d_index, domain in enumerate(item["domains"], start=1):
            d_cur = conn.execute(
                "INSERT INTO syllabus_domains (syllabus_id, code, name, weight, sort_order) "
                "VALUES (?, ?, ?, ?, ?)",
                (syllabus_id, domain["code"], domain["name"], domain["weight"], d_index),
            )
            domain_id = int(d_cur.lastrowid)
            for n_index, node in enumerate(domain["nodes"], start=1):
                conn.execute(
                    "INSERT INTO syllabus_nodes (syllabus_id, domain_id, code, name, points, "
                    "quota, sort_order) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (syllabus_id, domain_id, node["code"], node["name"],
                     node.get("points") or "", node["quota"], n_index),
                )
        _seed_bind_and_backfill(conn, syllabus_id, int(category["id"]), item["path"])


# ---------------------------------------------------------------------------
# 视图组装
# ---------------------------------------------------------------------------
def _syllabus_basic(row: dict, *, admin: bool = False) -> dict:
    data = {
        "id": _int(row.get("id")),
        "category_id": _int(row.get("category_id")),
        "exam_code": row.get("exam_code") or "",
        "version": row.get("version") or "",
        "status": row.get("status") or "draft",
        "status_label": STATUS_LABELS.get(row.get("status") or "draft", ""),
        "effective_from": _date_str(row.get("effective_from")),
        "effective_to": _date_str(row.get("effective_to")),
        "duration_minutes": _int(row.get("duration_minutes")),
        "total_questions": _int(row.get("total_questions")),
        "single_count": _int(row.get("single_count")),
        "multiple_count": _int(row.get("multiple_count")),
        "total_score": _float(row.get("total_score")),
        "pass_score": _float(row.get("pass_score")),
        "source_level": row.get("source_level") or "B",
        "source_level_label": SOURCE_LEVEL_LABELS.get(row.get("source_level") or "B", ""),
        "source_url": row.get("source_url") or "",
        "checked_at": _date_str(row.get("checked_at")),
        "checked_by": row.get("checked_by") or "",
        "notes": row.get("notes") or "",
    }
    if admin:
        data.update({
            "created_by": row.get("created_by") or "",
            "created_at": str(row.get("created_at") or ""),
            "updated_at": str(row.get("updated_at") or ""),
        })
    return data


def _load_full(conn, row: dict, *, admin: bool = False) -> dict:
    """组装大纲完整视图：基本信息 + 域 / 知识点（带已挂题数）+ 统计。"""
    syllabus_id = _int(row["id"])
    counts = _node_counts(conn, syllabus_id)
    domain_rows = conn.execute(
        "SELECT * FROM syllabus_domains WHERE syllabus_id = ? ORDER BY sort_order, id",
        (syllabus_id,),
    ).fetchall()
    node_rows = conn.execute(
        "SELECT * FROM syllabus_nodes WHERE syllabus_id = ? ORDER BY domain_id, sort_order, id",
        (syllabus_id,),
    ).fetchall()
    nodes_by_domain: dict[int, list[dict]] = {}
    for nrow in node_rows:
        node = dict(nrow)
        cnt = counts.get(int(node["id"]), {"total": 0, "single": 0, "multiple": 0})
        item = {
            "id": _int(node["id"]),
            "domain_id": _int(node["domain_id"]),
            "code": node["code"],
            "name": node["name"],
            "points": node.get("points") or "",
            "point_list": _points_list(node.get("points")),
            "quota": _int(node.get("quota")),
            "sort_order": _int(node.get("sort_order")),
            "question_count": cnt["total"],
            "single_count": cnt["single"],
            "multiple_count": cnt["multiple"],
        }
        nodes_by_domain.setdefault(int(node["domain_id"]), []).append(item)

    domains = []
    for drow in domain_rows:
        domain = dict(drow)
        nodes = nodes_by_domain.get(int(domain["id"]), [])
        node_total = len(nodes)
        node_covered = sum(1 for n in nodes if n["question_count"] > 0)
        domains.append({
            "id": _int(domain["id"]),
            "code": domain["code"],
            "name": domain["name"],
            "weight": _float(domain.get("weight")),
            "sort_order": _int(domain.get("sort_order")),
            "quota": sum(n["quota"] for n in nodes),
            "question_count": sum(n["question_count"] for n in nodes),
            "node_count": node_total,
            "node_covered": node_covered,
            "coverage_pct": _pct(node_covered, node_total),
            "nodes": nodes,
        })

    data = _syllabus_basic(row, admin=admin)
    data["domains"] = domains
    data["stats"] = _stats_one(conn, syllabus_id)
    return data


def _cert_public(cat: dict) -> dict:
    return {
        "id": _int(cat.get("id")),
        "path_slug": cat.get("path_slug") or "",
        "cert_name": cat.get("cert_name") or "",
        "vendor_slug": cat.get("vendor_slug") or "",
        "vendor_name": cat.get("vendor_name") or "",
        "direction_slug": cat.get("direction_slug") or "",
        "direction_name": cat.get("direction_name") or "",
        "level_slug": cat.get("level_slug") or "",
        "level_name": cat.get("level_name") or "",
        "exam_code": cat.get("exam_code") or "",
    }


def _category_by_path(conn, path: str) -> Optional[dict]:
    row = conn.execute(
        "SELECT * FROM cert_categories WHERE path_slug = ?",
        ((path or "").strip("/"),),
    ).fetchone()
    return dict(row) if row else None


# ---------------------------------------------------------------------------
# 公开视图
# ---------------------------------------------------------------------------
def current_syllabus(category_id: int, conn=None) -> Optional[dict]:
    """现行已发布大纲（含域 / 知识点 / 统计）；无则返回 None。"""
    own = conn is None
    conn = conn or _conn()
    try:
        row = _current_row(conn, int(category_id))
        if not row:
            return None
        return _load_full(conn, row)
    finally:
        if own:
            conn.close()


def public_syllabus(path: str, version: Optional[str] = None) -> dict:
    """公开接口与详情页数据：默认现行大纲，``version`` 指定历史版本。"""
    conn = _conn()
    try:
        cat = _category_by_path(conn, path)
        if not cat:
            raise SyllabusError("认证不存在", 404, "NOT_FOUND")
        if version:
            row = conn.execute(
                "SELECT * FROM cert_syllabi WHERE category_id = ? AND version = ? "
                "AND status IN ('published', 'retired')",
                (int(cat["id"]), str(version)),
            ).fetchone()
            row = dict(row) if row else None
        else:
            row = _current_row(conn, int(cat["id"]))
        if not row:
            raise SyllabusError("该认证暂无已发布大纲", 404, "SYLLABUS_NOT_FOUND")
        full = _load_full(conn, row)
        return {
            "cert": _cert_public(cat),
            "syllabus": full,
            "domains": full["domains"],
            "stats": full["stats"],
            "is_current": row.get("status") == "published",
            "requested_version": str(version or ""),
        }
    finally:
        conn.close()


def versions(path: str) -> list[dict]:
    """公开版本列表（现行在前，其后按生效日期倒序）。"""
    conn = _conn()
    try:
        cat = _category_by_path(conn, path)
        if not cat:
            raise SyllabusError("认证不存在", 404, "NOT_FOUND")
        rows = conn.execute(
            "SELECT * FROM cert_syllabi WHERE category_id = ? "
            "AND status IN ('published', 'retired') "
            "ORDER BY CASE WHEN status = 'published' THEN 0 ELSE 1 END, "
            "effective_from DESC, id DESC",
            (int(cat["id"]),),
        ).fetchall()
        today = _today()
        out = []
        for row in rows:
            item = dict(row)
            out.append({
                "version": item["version"],
                "status": item["status"],
                "effective_from": _date_str(item.get("effective_from")),
                "effective_to": _date_str(item.get("effective_to")),
                "source_level": item.get("source_level") or "B",
                "checked_at": _date_str(item.get("checked_at")),
                "is_current": item["status"] == "published" and (
                    not _date_str(item.get("effective_to")) or _date_str(item.get("effective_to")) >= today
                ),
            })
        return out
    finally:
        conn.close()


def practice_options(path: str, syllabus_id: Optional[int] = None) -> dict:
    """按大纲练习面板数据：按域 / 节点的可选题量与题型。"""
    conn = _conn()
    try:
        cat = _category_by_path(conn, path)
        if not cat:
            raise SyllabusError("认证不存在", 404, "NOT_FOUND")
        if syllabus_id:
            row = _get_syllabus(conn, int(syllabus_id))
            if not row or int(row["category_id"]) != int(cat["id"]) or row["status"] != "published":
                raise SyllabusError("该认证暂无已发布大纲", 404, "SYLLABUS_NOT_FOUND")
        else:
            row = _current_row(conn, int(cat["id"]))
            if not row:
                raise SyllabusError("该认证暂无已发布大纲", 404, "SYLLABUS_NOT_FOUND")
        full = _load_full(conn, row)
        domains = []
        total = single = multiple = 0
        for domain in full["domains"]:
            d_single = sum(n["single_count"] for n in domain["nodes"])
            d_multiple = sum(n["multiple_count"] for n in domain["nodes"])
            d_total = sum(n["question_count"] for n in domain["nodes"])
            total += d_total
            single += d_single
            multiple += d_multiple
            domains.append({
                "code": domain["code"],
                "name": domain["name"],
                "weight": domain["weight"],
                "quota": domain["quota"],
                "question_count": d_total,
                "single_count": d_single,
                "multiple_count": d_multiple,
                "nodes": [
                    {
                        "id": node["id"],
                        "code": node["code"],
                        "name": node["name"],
                        "points": node["points"],
                        "quota": node["quota"],
                        "question_count": node["question_count"],
                        "single_count": node["single_count"],
                        "multiple_count": node["multiple_count"],
                    }
                    for node in domain["nodes"]
                ],
            })
        return {
            "cert": _cert_public(cat),
            "syllabus_id": _int(row["id"]),
            "version": row["version"],
            "exam_code": row.get("exam_code") or "",
            "source_level": row.get("source_level") or "B",
            "checked_at": _date_str(row.get("checked_at")),
            "duration_minutes": _int(row.get("duration_minutes")),
            "total_questions": _int(row.get("total_questions")),
            "single_count": _int(row.get("single_count")),
            "multiple_count": _int(row.get("multiple_count")),
            "domains": domains,
            "total": total,
            "by_type": {"single": single, "multiple": multiple},
            "has_questions": total > 0,
        }
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 发布校验与发布事务
# ---------------------------------------------------------------------------
def _age_days(date_text: str, today: Optional[date] = None) -> Optional[int]:
    if not date_text:
        return None
    try:
        base = datetime.strptime(date_text, "%Y-%m-%d").date()
    except ValueError:
        return None
    return ((today or date.today()) - base).days


def _validate(conn, syllabus_id: int, today: Optional[date] = None) -> dict:
    row = _get_syllabus(conn, syllabus_id)
    if not row:
        raise SyllabusError("大纲不存在", 404, "SYLLABUS_NOT_FOUND")
    today = today or date.today()
    full = _load_full(conn, row)
    domains = full["domains"]
    st = full["stats"]
    checks: list[dict] = []

    def add(key: str, label: str, level: str, ok: bool, message: str):
        checks.append({"key": key, "label": label, "level": level,
                       "ok": bool(ok), "message": message})

    # 1. 权重合计
    weight_sum = round(sum(d["weight"] for d in domains), 4)
    weight_ok = abs(weight_sum - 100.0) <= 0.01
    add("weight_sum", "权重合计", "hard", weight_ok,
        f"权重合计 {weight_sum:g}%" + ("，符合 100%" if weight_ok else "，应为 100%"))

    # 2. 知识域与知识点完整性
    problems = []
    if not domains:
        problems.append("至少需要 1 个知识域")
    for d in domains:
        if d["weight"] <= 0:
            problems.append(f"{d['code']} {d['name']} 权重需大于 0")
        if not d["nodes"]:
            problems.append(f"{d['code']} {d['name']} 至少需要 1 个知识点")
    add("structure", "知识域与知识点完整性", "hard", not problems,
        "；".join(problems) if problems else
        f"{len(domains)} 个知识域 · {st['node_total']} 个知识点")

    # 3. 题量一致性
    node_quota = sum(n["quota"] for d in domains for n in d["nodes"])
    total_q = _int(row.get("total_questions"))
    single_q = _int(row.get("single_count"))
    multiple_q = _int(row.get("multiple_count"))
    quota_ok = (
        total_q > 0 and node_quota == total_q and total_q == single_q + multiple_q
        and single_q >= 0 and multiple_q >= 0
    )
    if quota_ok:
        quota_msg = f"知识点配额合计 {node_quota} = 总题数 {total_q} = 单选 {single_q} + 多选 {multiple_q}"
    else:
        quota_msg = (
            f"配额不一致：知识点配额合计 {node_quota}，总题数 {total_q}，"
            f"单选 {single_q} + 多选 {multiple_q} = {single_q + multiple_q}"
        )
    add("quota_consistency", "题量一致性", "hard", quota_ok, quota_msg)

    # 4. 计分口径
    total_score = _float(row.get("total_score"))
    score_ok = abs(total_score - total_q) < 1e-6
    add("score_consistency", "计分口径", "hard", score_ok,
        f"站内满分 {total_score:g} / 总题数 {total_q}" + ("，一致" if score_ok else "，应相等"))

    # 5. 版本唯一：发布时同分类其他 published 自动 retired
    other = conn.execute(
        "SELECT version FROM cert_syllabi WHERE category_id = ? AND status = 'published' "
        "AND id <> ?",
        (int(row["category_id"]), int(syllabus_id)),
    ).fetchone()
    if other:
        msg = f"同分类现行版本 {other['version']} 将在发布后自动下线（retired）"
    else:
        msg = "同分类暂无其他现行版本"
    add("version_unique", "版本唯一", "hard", True, msg)

    # 6. 关联题库
    bank_row = conn.execute(
        "SELECT COUNT(*) AS c FROM question_banks WHERE syllabus_id = ? AND status = 'published'",
        (int(syllabus_id),),
    ).fetchone()
    bank_count = _int(bank_row["c"]) if bank_row else 0
    add("banks", "关联题库", "hard", bank_count >= 1,
        f"已关联 {bank_count} 套已发布题库" if bank_count else "至少需要 1 套已发布题库关联到当前大纲")

    # 软校验：知识点覆盖
    cov = st["node_covered"] / st["node_total"] if st["node_total"] else 0.0
    cov_ok = st["node_total"] > 0 and cov >= COVERAGE_TARGET
    add("coverage", "知识点覆盖", "soft", cov_ok,
        f"已覆盖 {st['node_covered']} / {st['node_total']} 个知识点（{_pct(st['node_covered'], st['node_total'])}%），"
        f"目标 ≥ {int(COVERAGE_TARGET * 100)}%")

    # 软校验：未挂载题目
    unbound = st.get("unbound_questions", 0)
    add("unbound", "未挂载题目", "soft", unbound == 0,
        "关联题库的题目均已挂载到知识点" if unbound == 0 else f"关联题库中还有 {unbound} 道题未挂载知识点")

    # 软校验：核对时效
    checked_at = _date_str(row.get("checked_at"))
    age = _age_days(checked_at, today)
    if age is None:
        checked_ok, checked_msg = False, "未填写核对日期"
    elif age > REVIEW_VALID_DAYS:
        checked_ok, checked_msg = False, f"核对日期 {checked_at} 距今 {age} 天，已超过 {REVIEW_VALID_DAYS} 天，请复核"
    else:
        checked_ok, checked_msg = True, f"核对日期 {checked_at}，距今 {age} 天"
    add("checked_at", "核对时效", "soft", checked_ok, checked_msg)

    hard_failed = [c for c in checks if c["level"] == "hard" and not c["ok"]]
    soft_failed = [c for c in checks if c["level"] == "soft" and not c["ok"]]
    return {
        "ok": not hard_failed,
        "checks": checks,
        "hard_failed": hard_failed,
        "soft_failed": soft_failed,
        "weight_sum": weight_sum,
        "node_quota": node_quota,
    }


def validate_publish(target, conn=None, today: Optional[date] = None) -> dict:
    """发布校验（表 14）：target 可传 syllabus_id 或含 id 的字典。"""
    syllabus_id = _int(target["id"]) if isinstance(target, dict) else _int(target)
    own = conn is None
    conn = conn or _conn()
    try:
        return _validate(conn, syllabus_id, today)
    finally:
        if own:
            conn.close()


def _audit(operator: str, action: str, syllabus_id: int, detail: Optional[dict] = None) -> None:
    """后台操作日志：写标准日志，并尽力追加到 data/audit.log（失败不影响业务）。"""
    payload = {"at": _now(), "operator": operator or "", "action": action,
               "syllabus_id": int(syllabus_id), "detail": detail or {}}
    logger.info("audit %s", json.dumps(payload, ensure_ascii=False))
    try:
        path = models.DB_PATH.parent / "audit.log"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(payload, ensure_ascii=False) + "\n")
    except Exception:  # noqa: BLE001
        pass


def publish_syllabus(syllabus_id: int, operator: str = "") -> dict:
    """发布新版本：硬校验通过后事务发布，同分类其他 published 自动 retired。"""
    conn = _conn()
    try:
        row = _get_syllabus(conn, syllabus_id)
        if not row:
            raise SyllabusError("大纲不存在", 404, "SYLLABUS_NOT_FOUND")
        if row["status"] == "published":
            raise SyllabusError("该大纲已是发布状态，无需重复发布", 409, "ALREADY_PUBLISHED")
        result = _validate(conn, int(syllabus_id))
        if not result["ok"]:
            raise SyllabusError(
                "发布校验未通过：" + "；".join(c["message"] for c in result["hard_failed"]),
                400, "PUBLISH_INVALID",
                {"errors": result["hard_failed"], "checks": result["checks"]},
            )
        today = _today()
        yesterday = (date.today() - timedelta(days=1)).isoformat()
        now = _now()
        conn.execute(
            "UPDATE cert_syllabi SET status = 'retired', effective_to = ?, updated_at = ? "
            "WHERE category_id = ? AND status = 'published' AND id <> ?",
            (_date_param(yesterday), now, int(row["category_id"]), int(syllabus_id)),
        )
        conn.execute(
            "UPDATE cert_syllabi SET status = 'published', updated_at = ? WHERE id = ?",
            (now, int(syllabus_id)),
        )
        if not _date_str(row.get("effective_from")):
            conn.execute(
                "UPDATE cert_syllabi SET effective_from = ? WHERE id = ?",
                (_date_param(today), int(syllabus_id)),
            )
        info = conn.execute(
            "SELECT COUNT(*) AS d FROM syllabus_domains WHERE syllabus_id = ?", (int(syllabus_id),)
        ).fetchone()
        nodes = conn.execute(
            "SELECT COUNT(*) AS n FROM syllabus_nodes WHERE syllabus_id = ?", (int(syllabus_id),)
        ).fetchone()
        conn.commit()
    finally:
        conn.close()
    _audit(operator, "syllabus.publish", int(syllabus_id),
           {"domains": _int(info["d"]) if info else 0, "nodes": _int(nodes["n"]) if nodes else 0})
    invalidate_stats()
    return get_detail(int(syllabus_id))


def retire_syllabus(syllabus_id: int, operator: str = "") -> dict:
    """下线已发布大纲：写 effective_to = 今天；之后认证页回退 exam_topics。"""
    conn = _conn()
    try:
        row = _get_syllabus(conn, syllabus_id)
        if not row:
            raise SyllabusError("大纲不存在", 404, "SYLLABUS_NOT_FOUND")
        if row["status"] != "published":
            raise SyllabusError("仅已发布的大纲可以下线", 409, "NOT_PUBLISHED")
        now = _now()
        conn.execute(
            "UPDATE cert_syllabi SET status = 'retired', effective_to = ?, updated_at = ? "
            "WHERE id = ? AND status = 'published'",
            (_date_param(_today()), now, int(syllabus_id)),
        )
        conn.commit()
    finally:
        conn.close()
    _audit(operator, "syllabus.retire", int(syllabus_id), {})
    invalidate_stats()
    return get_detail(int(syllabus_id))


def clone_syllabus(syllabus_id: int, version: str, operator: str = "") -> dict:
    """复制为草稿并指定新版本号，用于官方换版。"""
    version = _str(version)
    if not version:
        raise SyllabusError("请填写新版本号", 400, "VALIDATION")
    if len(version) > 24:
        raise SyllabusError("版本号不能超过 24 个字符", 400, "VALIDATION")
    conn = _conn()
    try:
        row = _get_syllabus(conn, syllabus_id)
        if not row:
            raise SyllabusError("大纲不存在", 404, "SYLLABUS_NOT_FOUND")
        dup = conn.execute(
            "SELECT id FROM cert_syllabi WHERE category_id = ? AND version = ?",
            (int(row["category_id"]), version),
        ).fetchone()
        if dup:
            raise SyllabusError(f"版本号 {version} 已存在，请换一个版本号", 409, "VERSION_EXISTS")
        full = _load_full(conn, row)
        now = _now()
        cur = conn.execute(
            "INSERT INTO cert_syllabi (category_id, exam_code, version, effective_from, "
            "effective_to, duration_minutes, total_questions, single_count, multiple_count, "
            "total_score, pass_score, source_level, source_url, checked_at, checked_by, "
            "status, notes, created_by, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'draft', ?, ?, ?, ?)",
            (
                int(row["category_id"]), row.get("exam_code") or "", version,
                _date_param(""), _date_param(""), _int(row.get("duration_minutes")),
                _int(row.get("total_questions")), _int(row.get("single_count")),
                _int(row.get("multiple_count")), _float(row.get("total_score")),
                _float(row.get("pass_score")), row.get("source_level") or "B",
                row.get("source_url") or "", _date_param(row.get("checked_at")),
                row.get("checked_by") or "", row.get("notes") or "", operator or "", now, now,
            ),
        )
        new_id = int(cur.lastrowid)
        for domain in full["domains"]:
            d_cur = conn.execute(
                "INSERT INTO syllabus_domains (syllabus_id, code, name, weight, sort_order) "
                "VALUES (?, ?, ?, ?, ?)",
                (new_id, domain["code"], domain["name"], domain["weight"], domain["sort_order"]),
            )
            domain_id = int(d_cur.lastrowid)
            for node in domain["nodes"]:
                conn.execute(
                    "INSERT INTO syllabus_nodes (syllabus_id, domain_id, code, name, points, "
                    "quota, sort_order) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (new_id, domain_id, node["code"], node["name"], node["points"],
                     node["quota"], node["sort_order"]),
                )
        conn.commit()
    finally:
        conn.close()
    _audit(operator, "syllabus.clone", int(syllabus_id), {"new_id": new_id, "version": version})
    invalidate_stats()
    return get_detail(new_id)


# ---------------------------------------------------------------------------
# 后台：列表 / 详情 / 新建 / 保存 / 挂载 / 缺口
# ---------------------------------------------------------------------------
def _primary_syllabus(rows: list[dict]) -> Optional[dict]:
    """同一分类下优先取现行 published，其次最近更新的 draft，再次 retired。"""
    if not rows:
        return None
    order = {"published": 0, "draft": 1, "retired": 2}

    def key(row):
        updated = str(row.get("updated_at") or row.get("created_at") or "")
        return (order.get(row.get("status") or "draft", 9), _neg_str(updated), -_int(row.get("id")))

    return sorted(rows, key=key)[0]


def _neg_str(text: str):
    # 让更新的时间排在前面：逐字符取反
    return tuple(-ord(ch) for ch in str(text))


def _review_info(rows: Iterable[dict], today: Optional[date] = None) -> tuple[int, str]:
    """待复核（超过 180 天或未填核对日期）的已发布大纲数量与下次核对日期。"""
    today = today or date.today()
    due = 0
    next_date: Optional[date] = None
    for row in rows:
        if row.get("status") != "published":
            continue
        checked = _date_str(row.get("checked_at"))
        age = _age_days(checked, today)
        if age is None or age > REVIEW_VALID_DAYS:
            due += 1
        try:
            base = datetime.strptime(checked, "%Y-%m-%d").date()
        except ValueError:
            continue
        candidate = base + timedelta(days=REVIEW_VALID_DAYS)
        if next_date is None or candidate < next_date:
            next_date = candidate
    return due, (next_date.isoformat() if next_date else "")


def _all_syllabi_rows(conn) -> list[dict]:
    return [dict(r) for r in conn.execute("SELECT * FROM cert_syllabi").fetchall()]


def admin_list(*, gap: bool = False, vendor: str = "", status: str = "",
               q: str = "", page: int = 1, page_size: int = 20) -> dict:
    """后台大纲列表 + 四项汇总 + 筛选分页（图 5 缺口看板）。"""
    conn = _conn()
    try:
        cats = [
            dict(r) for r in conn.execute(
                "SELECT * FROM cert_categories WHERE vendor_slug <> 'interview' "
                "ORDER BY vendor_slug, sort_order, id"
            ).fetchall()
        ]
        syllabi = _all_syllabi_rows(conn)
        by_cat: dict[int, list[dict]] = {}
        for row in syllabi:
            by_cat.setdefault(_int(row["category_id"]), []).append(row)
        stats_all = _stats_map(conn, published_only=False)
        d_counts = {
            _int(r["syllabus_id"]): _int(r["c"])
            for r in conn.execute(
                "SELECT syllabus_id, COUNT(*) AS c FROM syllabus_domains GROUP BY syllabus_id"
            ).fetchall()
        }
        n_counts = {
            _int(r["syllabus_id"]): _int(r["c"])
            for r in conn.execute(
                "SELECT syllabus_id, COUNT(*) AS c FROM syllabus_nodes GROUP BY syllabus_id"
            ).fetchall()
        }

        rows: list[dict] = []
        for cat in cats:
            cat_id = _int(cat["id"])
            chosen = _primary_syllabus(by_cat.get(cat_id, []))
            if chosen:
                sid = _int(chosen["id"])
                st = stats_all.get(sid) or _shape_stats(None, sid)
                status_value = chosen.get("status") or "draft"
                row = {
                    "category_id": cat_id,
                    "cert_name": cat.get("cert_name") or "",
                    "path_slug": cat.get("path_slug") or "",
                    "vendor_slug": cat.get("vendor_slug") or "",
                    "vendor_name": cat.get("vendor_name") or "",
                    "syllabus_id": sid,
                    "version": chosen.get("version") or "",
                    "exam_code": chosen.get("exam_code") or "",
                    "status": status_value,
                    "status_label": STATUS_LABELS.get(status_value, status_value),
                    "source_level": chosen.get("source_level") or "B",
                    "source_level_label": SOURCE_LEVEL_LABELS.get(chosen.get("source_level") or "B", ""),
                    "checked_at": _date_str(chosen.get("checked_at")),
                    "effective_from": _date_str(chosen.get("effective_from")),
                    "effective_to": _date_str(chosen.get("effective_to")),
                    "domain_count": d_counts.get(sid, 0),
                    "node_count": n_counts.get(sid, 0),
                    "node_total": st["node_total"],
                    "node_covered": st["node_covered"],
                    "coverage_pct": st["coverage_pct"],
                    "quota_total": st["quota_total"],
                    "question_bound": st["question_bound"],
                    "quota_pct": st["quota_pct"],
                    "gap": st["gap_total"],
                    "over_quota": st["over_quota"],
                    "missing": False,
                    "updated_at": str(chosen.get("updated_at") or chosen.get("created_at") or ""),
                }
            else:
                row = {
                    "category_id": cat_id,
                    "cert_name": cat.get("cert_name") or "",
                    "path_slug": cat.get("path_slug") or "",
                    "vendor_slug": cat.get("vendor_slug") or "",
                    "vendor_name": cat.get("vendor_name") or "",
                    "syllabus_id": 0,
                    "version": "",
                    "exam_code": cat.get("exam_code") or "",
                    "status": "missing",
                    "status_label": STATUS_LABELS["missing"],
                    "source_level": "",
                    "source_level_label": "",
                    "checked_at": "",
                    "effective_from": "",
                    "effective_to": "",
                    "domain_count": 0,
                    "node_count": 0,
                    "node_total": 0,
                    "node_covered": 0,
                    "coverage_pct": 0.0,
                    "quota_total": 0,
                    "question_bound": 0,
                    "quota_pct": 0.0,
                    "gap": 0,
                    "over_quota": False,
                    "missing": True,
                    "updated_at": "",
                }
            rows.append(row)

        # 汇总（基于全部认证，不受筛选影响）
        published_rows = [r for r in rows if r["status"] == "published"]
        recorded = sum(1 for r in rows if not r["missing"])
        summary = {
            "total_certs": len(rows),
            "recorded": recorded,
            "published": sum(1 for r in rows if r["status"] == "published"),
            "draft": sum(1 for r in rows if r["status"] == "draft"),
            "retired": sum(1 for r in rows if r["status"] == "retired"),
            "missing": sum(1 for r in rows if r["missing"]),
            "syllabi_published": len(published_rows),
            "domain_total": sum(r["domain_count"] for r in published_rows),
            "node_total": sum(r["node_total"] for r in published_rows),
            "node_covered": sum(r["node_covered"] for r in published_rows),
            "coverage_pct": _pct(
                sum(r["node_covered"] for r in published_rows),
                sum(r["node_total"] for r in published_rows),
            ),
            "quota_total": sum(r["quota_total"] for r in published_rows),
            "question_bound": sum(r["question_bound"] for r in published_rows),
            "quota_pct": _pct(
                sum(r["question_bound"] for r in published_rows),
                sum(r["quota_total"] for r in published_rows),
            ),
            "gap_total": sum(r["gap"] for r in published_rows),
        }
        review_rows = [
            {"status": "published", "checked_at": r["checked_at"]}
            for r in rows if r["status"] == "published"
        ]
        review_due, next_check = _review_info(review_rows)
        summary["review_due"] = review_due
        summary["next_check_date"] = next_check

        vendors_map: dict[str, str] = {}
        for cat in cats:
            vendors_map.setdefault(cat.get("vendor_slug") or "", cat.get("vendor_name") or "")
        vendors = [{"slug": slug, "name": name} for slug, name in vendors_map.items()]

        categories = [
            {
                "id": _int(cat["id"]),
                "cert_name": cat.get("cert_name") or "",
                "path_slug": cat.get("path_slug") or "",
                "vendor_name": cat.get("vendor_name") or "",
                "exam_code": cat.get("exam_code") or "",
                "has_syllabus": bool(by_cat.get(_int(cat["id"]))),
            }
            for cat in cats
        ]

        # 筛选
        vendor = (vendor or "").strip()
        status = (status or "").strip().lower()
        keyword = (q or "").strip().lower()

        def match(row: dict) -> bool:
            if vendor and vendor not in ("all", "全部") and row["vendor_slug"] != vendor:
                return False
            if status and status not in ("all", "全部"):
                if status == "missing":
                    if not row["missing"]:
                        return False
                elif row["status"] != status:
                    return False
            if gap and not (row["missing"] or row["gap"] > 0):
                return False
            if keyword:
                hay = " ".join([
                    row["cert_name"], row["path_slug"], row["vendor_name"],
                    row["version"], row["exam_code"],
                ]).lower()
                if keyword not in hay:
                    return False
            return True

        filtered = [r for r in rows if match(r)]
        total = len(filtered)
        try:
            page = max(1, int(page))
        except (TypeError, ValueError):
            page = 1
        try:
            page_size = min(100, max(1, int(page_size)))
        except (TypeError, ValueError):
            page_size = 20
        pages = max(1, math.ceil(total / page_size)) if total else 1
        if page > pages:
            page = pages
        start = (page - 1) * page_size
        page_items = filtered[start:start + page_size]
        return {
            "items": page_items,
            "total": total,
            "all_total": len(rows),
            "page": page,
            "page_size": page_size,
            "pages": pages,
            "summary": summary,
            "vendors": vendors,
            "categories": categories,
            "filters": {"gap": bool(gap), "vendor": vendor, "status": status, "q": (q or "").strip()},
        }
    finally:
        conn.close()


def get_detail(syllabus_id: int) -> dict:
    """后台大纲详情：基本信息、域与知识点、关联题库、校验结果、历史版本。"""
    conn = _conn()
    try:
        row = _get_syllabus(conn, syllabus_id)
        if not row:
            raise SyllabusError("大纲不存在", 404, "SYLLABUS_NOT_FOUND")
        full = _load_full(conn, row, admin=True)
        cat = conn.execute(
            "SELECT * FROM cert_categories WHERE id = ?", (int(row["category_id"]),)
        ).fetchone()
        cat = dict(cat) if cat else {}
        banks = _linked_banks(conn, int(syllabus_id))
        for b in banks:
            b["linked"] = True
            b["total_questions"] = _int(b.get("total_questions"))
            b["active_count"] = _int(b.get("active_count"))
            b["bound_count"] = _int(b.get("bound_count"))
            b["status_label"] = {"draft": "草稿", "published": "已发布", "disabled": "已停用"}.get(
                b.get("status") or "", b.get("status") or ""
            )
        linked_ids = {_int(b["id"]) for b in banks}
        available = []
        cat_banks = conn.execute(
            "SELECT b.*, "
            "(SELECT COUNT(*) FROM bank_questions q WHERE q.bank_id = b.id AND q.status = 'active') AS active_count "
            "FROM question_banks b WHERE b.status <> 'disabled' AND "
            "(b.category_id = ? OR b.cert_path = ?) ORDER BY b.status = 'published' DESC, b.id",
            (int(row["category_id"]), cat.get("path_slug") or ""),
        ).fetchall()
        for item in cat_banks:
            bank = dict(item)
            bank_id = _int(bank["id"])
            if bank_id in linked_ids:
                continue
            if bank.get("syllabus_id") and _int(bank["syllabus_id"]) != int(syllabus_id):
                continue
            available.append({
                "id": bank_id,
                "slug": bank.get("slug") or "",
                "name": bank.get("name") or "",
                "status": bank.get("status") or "",
                "total_questions": _int(bank.get("total_questions")),
                "active_count": _int(bank.get("active_count")),
                "linked": False,
            })
        validation = _validate(conn, int(syllabus_id))
        version_rows = conn.execute(
            "SELECT id, version, status, effective_from, effective_to, updated_at "
            "FROM cert_syllabi WHERE category_id = ? ORDER BY id DESC",
            (int(row["category_id"]),),
        ).fetchall()
        versions_list = []
        for v_row in version_rows:
            v = dict(v_row)
            versions_list.append({
                "id": _int(v["id"]),
                "version": v["version"],
                "status": v["status"],
                "status_label": STATUS_LABELS.get(v["status"] or "", ""),
                "effective_from": _date_str(v.get("effective_from")),
                "effective_to": _date_str(v.get("effective_to")),
                "is_current": _int(v["id"]) == int(syllabus_id),
            })
        full.update({
            "category": _cert_public(cat) if cat else {},
            "cert_name": cat.get("cert_name") or "",
            "path_slug": cat.get("path_slug") or "",
            "vendor_slug": cat.get("vendor_slug") or "",
            "vendor_name": cat.get("vendor_name") or "",
            "banks": banks,
            "available_banks": available,
            "checks": validation["checks"],
            "publish_ok": validation["ok"],
            "hard_failed": validation["hard_failed"],
            "soft_failed": validation["soft_failed"],
            "versions": versions_list,
            "can_edit": row.get("status") == "draft",
            "unbound_questions": full["stats"].get("unbound_questions", 0),
        })
        return full
    finally:
        conn.close()


def create_syllabus(payload: dict, operator: str = "") -> dict:
    """新建草稿：category_id、exam_code、version 必填（version 同分类唯一）。"""
    payload = payload if isinstance(payload, dict) else {}
    category_id = _int(payload.get("category_id"))
    if not category_id:
        raise SyllabusError("请选择认证分类", 400, "VALIDATION")
    version = _str(payload.get("version"))
    if not version:
        raise SyllabusError("请填写大纲版本号", 400, "VALIDATION")
    if len(version) > 24:
        raise SyllabusError("版本号不能超过 24 个字符", 400, "VALIDATION")
    exam_code = _str(payload.get("exam_code"))
    if len(exam_code) > 48:
        raise SyllabusError("考试代码不能超过 48 个字符", 400, "VALIDATION")
    conn = _conn()
    try:
        cat = conn.execute(
            "SELECT * FROM cert_categories WHERE id = ?", (category_id,)
        ).fetchone()
        if not cat or cat["vendor_slug"] == "interview":
            raise SyllabusError("认证分类不存在", 404, "CATEGORY_NOT_FOUND")
        cat = dict(cat)
        dup = conn.execute(
            "SELECT id FROM cert_syllabi WHERE category_id = ? AND version = ?",
            (category_id, version),
        ).fetchone()
        if dup:
            raise SyllabusError(f"版本号 {version} 已存在，请换一个版本号", 409, "VERSION_EXISTS")
        now = _now()
        cur = conn.execute(
            "INSERT INTO cert_syllabi (category_id, exam_code, version, effective_from, "
            "effective_to, duration_minutes, total_questions, single_count, multiple_count, "
            "total_score, pass_score, source_level, source_url, checked_at, checked_by, "
            "status, notes, created_by, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, 0, 0, 0, 0, 0, 0, 'B', '', ?, '', 'draft', '', ?, ?, ?)",
            (
                category_id, exam_code or (cat.get("exam_code") or ""), version,
                _date_param(""), _date_param(""), _date_param(""), operator or "", now, now,
            ),
        )
        new_id = int(cur.lastrowid)
        conn.commit()
    finally:
        conn.close()
    _audit(operator, "syllabus.create", new_id, {"version": version})
    invalidate_stats()
    return get_detail(new_id)


def _existing_ids(conn, table: str, syllabus_id: int) -> set[int]:
    rows = conn.execute(
        f"SELECT id FROM {table} WHERE syllabus_id = ?", (int(syllabus_id),)
    ).fetchall()
    return {_int(r["id"]) for r in rows}


def _save_structure(conn, syllabus_id: int, domains_payload) -> None:
    """整体保存知识域与知识点：按 id 增量更新，保留已挂载题目的节点 id。"""
    if domains_payload is None:
        return
    if not isinstance(domains_payload, list):
        raise SyllabusError("domains 必须是数组", 400, "VALIDATION")
    if len(domains_payload) > 60:
        raise SyllabusError("知识域数量不能超过 60 个", 400, "VALIDATION")

    existing_domains = _existing_ids(conn, "syllabus_domains", syllabus_id)
    existing_nodes = _existing_ids(conn, "syllabus_nodes", syllabus_id)
    # 先把旧编码改成临时编码，避免重排（D1→D2）时撞唯一键
    for d_id in existing_domains:
        conn.execute("UPDATE syllabus_domains SET code = ? WHERE id = ?",
                     (f"_d{d_id}", d_id))
    for n_id in existing_nodes:
        conn.execute("UPDATE syllabus_nodes SET code = ? WHERE id = ?",
                     (f"_n{n_id}", n_id))

    used_domains: set[int] = set()
    used_nodes: set[int] = set()
    for d_index, raw_domain in enumerate(domains_payload, start=1):
        if not isinstance(raw_domain, dict):
            raise SyllabusError("知识域格式不正确", 400, "VALIDATION")
        d_name = _str(raw_domain.get("name"))
        if not d_name:
            raise SyllabusError(f"第 {d_index} 个知识域缺少名称", 400, "VALIDATION")
        if len(d_name) > 160:
            raise SyllabusError(f"知识域名称不能超过 160 个字符：{d_name[:20]}…", 400, "VALIDATION")
        weight = _float(raw_domain.get("weight"), 0.0)
        if weight < 0 or weight > 100:
            raise SyllabusError(f"知识域「{d_name}」权重应在 0–100 之间", 400, "VALIDATION")
        domain_code = f"D{d_index}"
        raw_domain_id = _int(raw_domain.get("id"), 0)
        if raw_domain_id and raw_domain_id in existing_domains and raw_domain_id not in used_domains:
            domain_id = raw_domain_id
            conn.execute(
                "UPDATE syllabus_domains SET code = ?, name = ?, weight = ?, sort_order = ? "
                "WHERE id = ? AND syllabus_id = ?",
                (domain_code, d_name, round(weight, 2), d_index, domain_id, int(syllabus_id)),
            )
        else:
            cur = conn.execute(
                "INSERT INTO syllabus_domains (syllabus_id, code, name, weight, sort_order) "
                "VALUES (?, ?, ?, ?, ?)",
                (int(syllabus_id), domain_code, d_name, round(weight, 2), d_index),
            )
            domain_id = int(cur.lastrowid)
        used_domains.add(domain_id)

        nodes_payload = raw_domain.get("nodes") or []
        if not isinstance(nodes_payload, list):
            raise SyllabusError(f"知识域「{d_name}」的 nodes 必须是数组", 400, "VALIDATION")
        if len(nodes_payload) > 200:
            raise SyllabusError(f"知识域「{d_name}」知识点数量不能超过 200 个", 400, "VALIDATION")
        for n_index, raw_node in enumerate(nodes_payload, start=1):
            if not isinstance(raw_node, dict):
                raise SyllabusError("知识点格式不正确", 400, "VALIDATION")
            n_name = _str(raw_node.get("name"))
            if not n_name:
                raise SyllabusError(
                    f"知识域「{d_name}」第 {n_index} 个知识点缺少名称", 400, "VALIDATION")
            if len(n_name) > 200:
                raise SyllabusError(f"知识点名称不能超过 200 个字符：{n_name[:20]}…", 400, "VALIDATION")
            node_code = f"{domain_code}-{n_index:02d}"
            quota = _int(raw_node.get("quota"), 0)
            if quota < 0 or quota > 65535:
                raise SyllabusError(f"知识点「{n_name}」配额应在 0–65535 之间", 400, "VALIDATION")
            points = _str(raw_node.get("points"))
            if len(points) > 4000:
                points = points[:4000]
            raw_node_id = _int(raw_node.get("id"), 0)
            if raw_node_id and raw_node_id in existing_nodes and raw_node_id not in used_nodes:
                node_id = raw_node_id
                conn.execute(
                    "UPDATE syllabus_nodes SET syllabus_id = ?, domain_id = ?, code = ?, name = ?, "
                    "points = ?, quota = ?, sort_order = ? WHERE id = ?",
                    (int(syllabus_id), domain_id, node_code, n_name, points, quota, n_index, node_id),
                )
            else:
                cur = conn.execute(
                    "INSERT INTO syllabus_nodes (syllabus_id, domain_id, code, name, points, "
                    "quota, sort_order) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (int(syllabus_id), domain_id, node_code, n_name, points, quota, n_index),
                )
                node_id = int(cur.lastrowid)
            used_nodes.add(node_id)

    for n_id in existing_nodes - used_nodes:
        conn.execute("DELETE FROM syllabus_nodes WHERE id = ? AND syllabus_id = ?",
                     (n_id, int(syllabus_id)))
    for d_id in existing_domains - used_domains:
        conn.execute("DELETE FROM syllabus_domains WHERE id = ? AND syllabus_id = ?",
                     (d_id, int(syllabus_id)))


def save_syllabus(syllabus_id: int, payload: dict, operator: str = "") -> dict:
    """保存草稿：基本信息 + 知识域 / 知识点整体替换。非草稿状态拒绝修改。"""
    payload = payload if isinstance(payload, dict) else {}
    conn = _conn()
    try:
        row = _get_syllabus(conn, syllabus_id)
        if not row:
            raise SyllabusError("大纲不存在", 404, "SYLLABUS_NOT_FOUND")
        if row.get("status") == "published":
            raise SyllabusError("已发布版本不可修改，请克隆为新版本后再编辑", 409, "PUBLISHED_LOCKED")
        if row.get("status") == "retired":
            raise SyllabusError("历史版本已下线不可修改，请克隆为新版本后再编辑", 409, "RETIRED_LOCKED")

        def pick(key: str, default):
            return payload[key] if key in payload else default

        exam_code = _str(pick("exam_code", row.get("exam_code") or ""))
        if len(exam_code) > 48:
            raise SyllabusError("考试代码不能超过 48 个字符", 400, "VALIDATION")
        version = _str(pick("version", row.get("version") or ""))
        if not version:
            raise SyllabusError("版本号不能为空", 400, "VALIDATION")
        if len(version) > 24:
            raise SyllabusError("版本号不能超过 24 个字符", 400, "VALIDATION")
        if version != row.get("version"):
            dup = conn.execute(
                "SELECT id FROM cert_syllabi WHERE category_id = ? AND version = ? AND id <> ?",
                (int(row["category_id"]), version, int(syllabus_id)),
            ).fetchone()
            if dup:
                raise SyllabusError(f"版本号 {version} 已存在，请换一个版本号", 409, "VERSION_EXISTS")

        effective_from = _parse_date(pick("effective_from", _date_str(row.get("effective_from"))))
        effective_to = _parse_date(pick("effective_to", _date_str(row.get("effective_to"))))
        duration = _int(pick("duration_minutes", _int(row.get("duration_minutes"))), 0)
        if duration < 0 or duration > 1440:
            raise SyllabusError("考试时长应在 0–1440 分钟之间", 400, "VALIDATION")
        total_questions = _int(pick("total_questions", _int(row.get("total_questions"))), 0)
        if total_questions < 0 or total_questions > 65535:
            raise SyllabusError("总题数应在 0–65535 之间", 400, "VALIDATION")
        single_count = _int(pick("single_count", _int(row.get("single_count"))), 0)
        multiple_count = _int(pick("multiple_count", _int(row.get("multiple_count"))), 0)
        if single_count < 0 or multiple_count < 0 or single_count > 65535 or multiple_count > 65535:
            raise SyllabusError("单选 / 多选题量应在 0–65535 之间", 400, "VALIDATION")
        pass_score = _float(pick("pass_score", _float(row.get("pass_score"))), 0.0)
        if pass_score < 0:
            raise SyllabusError("及格分不能为负数", 400, "VALIDATION")
        source_level = _str(pick("source_level", row.get("source_level") or "B")).upper()
        if source_level not in ("A", "B", "C"):
            source_level = "B"
        source_url = _str(pick("source_url", row.get("source_url") or ""))
        if len(source_url) > 500:
            raise SyllabusError("来源链接不能超过 500 个字符", 400, "VALIDATION")
        checked_at = _parse_date(pick("checked_at", _date_str(row.get("checked_at"))))
        checked_by = _str(pick("checked_by", row.get("checked_by") or ""))
        if len(checked_by) > 64:
            raise SyllabusError("核对人不能超过 64 个字符", 400, "VALIDATION")
        notes = _str(pick("notes", row.get("notes") or ""))
        if len(notes) > 500:
            raise SyllabusError("备注不能超过 500 个字符", 400, "VALIDATION")

        # total_score 恒等于 total_questions（表结构 CHECK 约束的接口层双保险）
        total_score = float(total_questions)

        if "domains" in payload:
            _save_structure(conn, int(syllabus_id), payload.get("domains"))

        conn.execute(
            "UPDATE cert_syllabi SET exam_code = ?, version = ?, effective_from = ?, "
            "effective_to = ?, duration_minutes = ?, total_questions = ?, single_count = ?, "
            "multiple_count = ?, total_score = ?, pass_score = ?, source_level = ?, "
            "source_url = ?, checked_at = ?, checked_by = ?, notes = ?, updated_at = ? "
            "WHERE id = ?",
            (
                exam_code, version, _date_param(effective_from), _date_param(effective_to),
                duration, total_questions, single_count, multiple_count, total_score,
                pass_score, source_level, source_url, _date_param(checked_at), checked_by,
                notes, _now(), int(syllabus_id),
            ),
        )
        conn.commit()
    finally:
        conn.close()
    _audit(operator, "syllabus.save", int(syllabus_id), {"version": version})
    invalidate_stats()
    return get_detail(int(syllabus_id))


def bind_questions(syllabus_id: int, question_ids, node_id: int = 0,
                   operator: str = "", bank_id: int = 0) -> dict:
    """批量挂载 / 解绑题目，或把同分类题库关联到当前大纲。

    - ``bank_id`` 非 0：把该题库的 ``syllabus_id`` 指向当前大纲（用于「关联题库」下拉）；
    - ``node_id`` 为 0：把题目从知识点解绑；否则挂到该知识点（必须属于当前大纲）。
    """
    ids = []
    for raw in (question_ids or []):
        value = _int(raw, 0)
        if value > 0:
            ids.append(value)
    ids = list(dict.fromkeys(ids))
    if len(ids) > MAX_BIND_QUESTIONS:
        raise SyllabusError(f"单次最多挂载 {MAX_BIND_QUESTIONS} 道题", 400, "VALIDATION")
    node_id = _int(node_id, 0)
    bank_id = _int(bank_id, 0)

    conn = _conn()
    try:
        row = _get_syllabus(conn, syllabus_id)
        if not row:
            raise SyllabusError("大纲不存在", 404, "SYLLABUS_NOT_FOUND")
        if row.get("status") == "retired":
            raise SyllabusError("已下线大纲不可再挂载题目", 409, "RETIRED_LOCKED")
        syllabus_id = int(syllabus_id)
        cat = conn.execute(
            "SELECT * FROM cert_categories WHERE id = ?", (int(row["category_id"]),)
        ).fetchone()
        cert_path = cat["path_slug"] if cat else ""

        linked_now = 0
        if bank_id:
            bank_row = conn.execute(
                "SELECT * FROM question_banks WHERE id = ?", (bank_id,)
            ).fetchone()
            if not bank_row:
                raise SyllabusError("题库不存在", 404, "BANK_NOT_FOUND")
            bank = dict(bank_row)
            if bank.get("syllabus_id") and _int(bank["syllabus_id"]) != syllabus_id:
                # 同认证下允许把题库改挂到当前版本（换版 / 克隆场景），跨认证拒绝
                owner = conn.execute(
                    "SELECT category_id FROM cert_syllabi WHERE id = ?",
                    (_int(bank["syllabus_id"]),),
                ).fetchone()
                if not owner or _int(owner["category_id"]) != int(row["category_id"]):
                    raise SyllabusError("该题库已归属其他认证的大纲，不能关联", 409, "BANK_IN_USE")
            same_cert = (
                _int(bank.get("category_id")) == int(row["category_id"])
                or (bank.get("cert_path") or "") == cert_path
            )
            if not same_cert:
                raise SyllabusError("只能关联当前认证下的题库", 400, "VALIDATION")
            conn.execute(
                "UPDATE question_banks SET syllabus_id = ?, updated_at = ? WHERE id = ?",
                (syllabus_id, _now(), bank_id),
            )
            linked_now = 1

        if node_id:
            node = conn.execute(
                "SELECT id FROM syllabus_nodes WHERE id = ? AND syllabus_id = ?",
                (node_id, syllabus_id),
            ).fetchone()
            if not node:
                raise SyllabusError("知识点不存在或不属于当前大纲", 400, "VALIDATION")

        updated = 0
        if ids:
            marks = ",".join("?" for _ in ids)
            rows = conn.execute(
                f"SELECT bq.id, bq.bank_id, b.status AS bank_status, b.syllabus_id AS bank_syllabus, "
                f"b.category_id AS bank_category, b.cert_path AS bank_cert_path "
                f"FROM bank_questions bq JOIN question_banks b ON b.id = bq.bank_id "
                f"WHERE bq.id IN ({marks})",
                tuple(ids),
            ).fetchall()
            found = {_int(r["id"]): dict(r) for r in rows}
            missing = [str(qid) for qid in ids if qid not in found]
            if missing:
                raise SyllabusError(
                    f"有 {len(missing)} 道题不存在：{', '.join(missing[:5])}", 404, "QUESTION_NOT_FOUND")
            # 题目所在题库若尚未归属任何大纲，且属于当前认证，则自动关联
            for item in found.values():
                b_sid = _int(item.get("bank_syllabus"), 0)
                same_cert = (
                    _int(item.get("bank_category")) == int(row["category_id"])
                    or (item.get("bank_cert_path") or "") == cert_path
                )
                if b_sid and b_sid != syllabus_id:
                    raise SyllabusError("所选题目属于其他大纲的题库，不能跨大纲挂载", 400, "VALIDATION")
                if not b_sid:
                    if not same_cert:
                        raise SyllabusError("所选题目不属于当前认证的题库", 400, "VALIDATION")
                    conn.execute(
                        "UPDATE question_banks SET syllabus_id = ? WHERE id = ? AND syllabus_id IS NULL",
                        (syllabus_id, _int(item["bank_id"])),
                    )
            for qid in ids:
                conn.execute(
                    "UPDATE bank_questions SET syllabus_node_id = ?, updated_at = ? WHERE id = ?",
                    (node_id or None, _now(), qid),
                )
            updated = len(ids)
        conn.commit()
    finally:
        conn.close()
    _audit(operator, "syllabus.bind", int(syllabus_id),
           {"node_id": node_id, "count": updated, "bank_id": bank_id})
    invalidate_stats(int(syllabus_id))
    return get_detail(int(syllabus_id))


def gaps(syllabus_id: int) -> dict:
    """缺口明细：节点 × 配额 × 已挂 × 缺口 × 建议题型。"""
    conn = _conn()
    try:
        row = _get_syllabus(conn, syllabus_id)
        if not row:
            raise SyllabusError("大纲不存在", 404, "SYLLABUS_NOT_FOUND")
        full = _load_full(conn, row)
        single_total = _int(row.get("single_count"))
        multiple_total = _int(row.get("multiple_count"))
        if single_total + multiple_total > 0:
            ratio = single_total / (single_total + multiple_total)
        else:
            ratio = 0.7
        items = []
        for domain in full["domains"]:
            for node in domain["nodes"]:
                bound = node["question_count"]
                gap = max(0, node["quota"] - bound)
                suggest_single = int(round(gap * ratio))
                suggest_single = min(gap, max(0, suggest_single))
                suggest_multiple = gap - suggest_single
                if gap <= 0:
                    suggest_text = ""
                elif multiple_total <= 0:
                    suggest_text = f"单选 {gap}"
                elif single_total <= 0:
                    suggest_text = f"多选 {gap}"
                else:
                    suggest_text = f"单选 {suggest_single} / 多选 {suggest_multiple}"
                items.append({
                    "domain_code": domain["code"],
                    "domain_name": domain["name"],
                    "node_id": node["id"],
                    "node_code": node["code"],
                    "node_name": node["name"],
                    "points": node["points"],
                    "quota": node["quota"],
                    "bound": bound,
                    "gap": gap,
                    "over_quota": bound > node["quota"],
                    "suggest_single": suggest_single,
                    "suggest_multiple": suggest_multiple,
                    "suggested": suggest_text,
                })
        cat = conn.execute(
            "SELECT cert_name, path_slug FROM cert_categories WHERE id = ?",
            (int(row["category_id"]),),
        ).fetchone()
        return {
            "syllabus_id": _int(row["id"]),
            "version": row["version"],
            "cert_name": cat["cert_name"] if cat else "",
            "path_slug": cat["path_slug"] if cat else "",
            "items": items,
            "total_gap": sum(i["gap"] for i in items),
            "stats": full["stats"],
        }
    finally:
        conn.close()


def export_gaps_csv(*, gap: bool = True, vendor: str = "", status: str = "",
                    q: str = "") -> str:
    """按当前筛选导出缺口 CSV（UTF-8 BOM，Excel 可直接打开）。"""
    listing = admin_list(gap=gap, vendor=vendor, status=status, q=q, page=1, page_size=100)
    # admin_list 分页最多 100 条，这里按筛选条件重新取全量行
    total = listing["total"]
    rows = list(listing["items"])
    page = 2
    while len(rows) < total:
        chunk = admin_list(gap=gap, vendor=vendor, status=status, q=q,
                           page=page, page_size=100)
        if not chunk["items"]:
            break
        rows.extend(chunk["items"])
        page += 1
        if page > 50:
            break

    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow([
        "认证项目", "认证路径", "厂商", "大纲版本", "状态", "知识域编码", "知识域",
        "知识点编码", "知识点名称", "配额", "已挂", "缺口", "建议题型", "来源等级", "核对日期",
    ])
    conn = _conn()
    try:
        for item in rows:
            if item["missing"] or not item["syllabus_id"]:
                writer.writerow([
                    item["cert_name"], item["path_slug"], item["vendor_name"], "", "未录入",
                    "", "", "", "", "", "", "", "", "", "",
                ])
                continue
            detail = _load_full(conn, _get_syllabus(conn, item["syllabus_id"]))
            r_single = _int(detail["single_count"])
            r_multiple = _int(detail["multiple_count"])
            ratio = r_single / (r_single + r_multiple) if (r_single + r_multiple) > 0 else 0.7
            for domain in detail["domains"]:
                for node in domain["nodes"]:
                    gap_count = max(0, node["quota"] - node["question_count"])
                    if gap and gap_count <= 0:
                        continue
                    if gap_count > 0:
                        if r_multiple <= 0:
                            suggest = f"单选 {gap_count}"
                        elif r_single <= 0:
                            suggest = f"多选 {gap_count}"
                        else:
                            s_count = min(gap_count, max(0, int(round(gap_count * ratio))))
                            suggest = f"单选 {s_count} / 多选 {gap_count - s_count}"
                    else:
                        suggest = ""
                    writer.writerow([
                        item["cert_name"], item["path_slug"], item["vendor_name"],
                        detail["version"], detail["status_label"], domain["code"], domain["name"],
                        node["code"], node["name"], node["quota"], node["question_count"],
                        gap_count, suggest, detail["source_level"], detail["checked_at"],
                    ])
    finally:
        conn.close()
    return "\ufeff" + buffer.getvalue()


# ---------------------------------------------------------------------------
# 按大纲组卷
# ---------------------------------------------------------------------------
def split_by_weight(total: int, items: list, weight_of) -> dict:
    """最大余数法：按权重把 total 拆给 items，结果之和严格等于 total。"""
    items = list(items)
    if not items:
        return {}
    if total <= 0:
        return {item: 0 for item in items}
    weights = [max(0.0, _float(weight_of(item), 0.0)) for item in items]
    wsum = sum(weights)
    if wsum <= 0:
        weights = [1.0] * len(items)
        wsum = float(len(items))
    raw = {item: total * weights[index] / wsum for index, item in enumerate(items)}
    base = {item: int(math.floor(raw[item])) for item in items}
    rest = total - sum(base.values())
    order = sorted(range(len(items)),
                   key=lambda k: (raw[items[k]] - base[items[k]], -k), reverse=True)
    for k in order[:rest]:
        base[items[k]] += 1
    return base


def _plan_counts(domains: list[dict], domain_codes: list[str], node_ids: list[int],
                 count: int) -> tuple[dict[int, int], dict[str, int], list[dict], list[dict]]:
    """返回 (节点目标题数, 域目标题数, 选中的域, 选中的节点)。"""
    all_nodes: dict[int, dict] = {}
    for domain in domains:
        for node in domain["nodes"]:
            all_nodes[node["id"]] = {"node": node, "domain": domain}

    if node_ids:
        picked_nodes = [all_nodes[nid]["node"] for nid in node_ids if nid in all_nodes]
        node_quota = {n["id"]: max(_int(n["quota"]), 0) for n in picked_nodes}
        node_plan = split_by_weight(count, [n["id"] for n in picked_nodes],
                                    lambda nid: node_quota.get(nid, 0))
        picked_domains = []
        seen = set()
        for nid in node_ids:
            if nid in all_nodes:
                d = all_nodes[nid]["domain"]
                if d["code"] not in seen:
                    seen.add(d["code"])
                    picked_domains.append(d)
        domain_targets: dict[str, int] = {d["code"]: 0 for d in picked_domains}
        for node in picked_nodes:
            domain = all_nodes[node["id"]]["domain"]
            domain_targets[domain["code"]] = domain_targets.get(domain["code"], 0) + node_plan.get(node["id"], 0)
        return node_plan, domain_targets, picked_domains, picked_nodes

    code_set = set(domain_codes)
    picked_domains = [d for d in domains if d["code"] in code_set] if code_set else list(domains)
    domain_weight = {d["code"]: max(_float(d["weight"]), 0.0) for d in picked_domains}
    per_domain = split_by_weight(count, [d["code"] for d in picked_domains],
                                 lambda code: domain_weight.get(code, 0.0))
    node_plan: dict[int, int] = {}
    domain_targets = {}
    picked_nodes = []
    for domain in picked_domains:
        target = per_domain.get(domain["code"], 0)
        domain_targets[domain["code"]] = target
        avail_nodes = [n for n in domain["nodes"] if _int(n["question_count"]) > 0]
        if target <= 0 or not avail_nodes:
            continue
        node_quota = {n["id"]: max(_int(n["quota"]), 0) for n in avail_nodes}
        node_targets = split_by_weight(target, [n["id"] for n in avail_nodes],
                                       lambda nid: node_quota.get(nid, 0))
        for node in avail_nodes:
            node_plan[node["id"]] = node_plan.get(node["id"], 0) + node_targets.get(node["id"], 0)
            picked_nodes.append(node)
    return node_plan, domain_targets, picked_domains, picked_nodes


def _candidate_pools(conn, node_ids: list[int], types: str) -> dict[int, dict[str, list[int]]]:
    """查询候选题目并按节点 × 题型分桶（随机打乱顺序）。"""
    import random

    pools: dict[int, dict[str, list[int]]] = {nid: {"single": [], "multiple": []} for nid in node_ids}
    if not node_ids:
        return pools
    allowed = ("single", "multiple") if types == "mixed" else (types,)
    marks = ",".join("?" for _ in node_ids)
    type_marks = ",".join("?" for _ in allowed)
    rows = conn.execute(
        f"SELECT bq.id, bq.syllabus_node_id AS node_id, bq.type FROM bank_questions bq "
        f"JOIN question_banks b ON b.id = bq.bank_id "
        f"WHERE b.status = 'published' AND bq.status = 'active' "
        f"AND bq.syllabus_node_id IN ({marks}) AND bq.type IN ({type_marks}) "
        f"ORDER BY bq.id",
        tuple(node_ids) + tuple(allowed),
    ).fetchall()
    for row in rows:
        node_id = _int(row["node_id"])
        qtype = row["type"]
        if node_id in pools and qtype in pools[node_id]:
            pools[node_id][qtype].append(_int(row["id"]))
    rng = random.SystemRandom()
    for node_pool in pools.values():
        for ids in node_pool.values():
            rng.shuffle(ids)
    return pools


def resolve_scope(scope: dict, cert_path: str = "") -> dict:
    """解析按大纲组卷 scope：校验范围、按权重分题、逐节点抽题并回填余量。

    返回 ``{syllabus, bank, bank_id, syllabus_id, question_ids, scope_json,
    duration_minutes, total}``；业务错误以 ``practice_bank.PracticeError`` 抛出，
    错误码遵循表 12：SYLLABUS_NOT_FOUND(404) / NO_QUESTIONS(422) / BAD_SCOPE(400)。
    """
    import random

    if not isinstance(scope, dict):
        raise _practice_error("scope 参数格式不正确", 400, "BAD_SCOPE")
    scope_type = _str(scope.get("type") or "bank").lower()
    if scope_type != "syllabus":
        raise _practice_error("不支持的组卷类型", 400, "BAD_SCOPE")

    raw_count = scope.get("count", 20)
    if raw_count in (None, ""):
        raw_count = 20
    try:
        count = int(raw_count)
        if isinstance(raw_count, bool) or float(raw_count) != count:
            raise ValueError
    except (TypeError, ValueError):
        raise _practice_error("题量 count 必须是 1–100 的整数", 400, "BAD_SCOPE")
    if count < 1 or count > 100:
        raise _practice_error("题量 count 必须在 1–100 之间", 400, "BAD_SCOPE")

    types = _str(scope.get("types") or "mixed").lower()
    if types not in ("mixed", "single", "multiple"):
        raise _practice_error("题型 types 只支持 mixed / single / multiple", 400, "BAD_SCOPE")

    raw_codes = scope.get("domain_codes")
    if raw_codes in (None, ""):
        raw_codes = []
    if not isinstance(raw_codes, list):
        raise _practice_error("domain_codes 必须是数组", 400, "BAD_SCOPE")
    domain_codes = []
    for code in raw_codes:
        if isinstance(code, (dict, list)):
            raise _practice_error("domain_codes 必须是字符串数组", 400, "BAD_SCOPE")
        text = _str(code).upper()
        if text:
            domain_codes.append(text)
    domain_codes = list(dict.fromkeys(domain_codes))

    raw_node_ids = scope.get("node_ids")
    if raw_node_ids in (None, ""):
        raw_node_ids = []
    if not isinstance(raw_node_ids, list):
        raise _practice_error("node_ids 必须是数组", 400, "BAD_SCOPE")
    node_ids = []
    for value in raw_node_ids:
        if isinstance(value, bool):
            raise _practice_error("node_ids 必须是整数数组", 400, "BAD_SCOPE")
        try:
            nid = int(value)
        except (TypeError, ValueError):
            raise _practice_error("node_ids 必须是整数数组", 400, "BAD_SCOPE")
        if nid > 0:
            node_ids.append(nid)
    node_ids = list(dict.fromkeys(node_ids))

    raw_sid = scope.get("syllabus_id")
    conn = _conn()
    try:
        cat = None
        syl = None
        if raw_sid not in (None, ""):
            if isinstance(raw_sid, bool):
                raise _practice_error("syllabus_id 不合法", 400, "BAD_SCOPE")
            try:
                sid = int(raw_sid)
            except (TypeError, ValueError):
                raise _practice_error("syllabus_id 必须是整数", 400, "BAD_SCOPE")
            syl = _get_syllabus(conn, sid) if sid > 0 else None
            if not syl or syl.get("status") != "published":
                raise _practice_error("大纲不存在或尚未发布", 404, "SYLLABUS_NOT_FOUND")
            cat = conn.execute(
                "SELECT * FROM cert_categories WHERE id = ?", (int(syl["category_id"]),)
            ).fetchone()
            path = (cert_path or scope.get("cert_path") or scope.get("cert") or "").strip("/")
            if path and (not cat or cat["path_slug"] != path):
                raise _practice_error("该大纲不属于当前认证", 404, "SYLLABUS_NOT_FOUND")
        else:
            path = (cert_path or scope.get("cert_path") or scope.get("cert") or "").strip("/")
            if not path:
                raise _practice_error("缺少 syllabus_id 或认证路径", 400, "BAD_SCOPE")
            cat = _category_by_path(conn, path)
            if not cat:
                raise _practice_error("认证不存在或暂无已发布大纲", 404, "SYLLABUS_NOT_FOUND")
            syl = _current_row(conn, int(cat["id"]))
            if not syl:
                raise _practice_error("该认证暂无已发布大纲", 404, "SYLLABUS_NOT_FOUND")
        cert_path_value = (cat["path_slug"] if cat else "") or (cert_path or "").strip("/")
        syllabus_id = _int(syl["id"])
        full = _load_full(conn, syl)
        domains = full["domains"]
        all_nodes = [n for d in domains for n in d["nodes"]]
        known_codes = [d["code"] for d in domains]

        # 范围为空 / 编码不存在时，不建场次并返回可选范围
        if domain_codes and not any(code in known_codes for code in domain_codes):
            raise _practice_error(
                "所选知识域不存在或没有可用题", 422, "NO_QUESTIONS",
                {"available": _available_ranges(domains), "syllabus_id": syllabus_id},
            )
        if node_ids:
            own_ids = {n["id"] for n in all_nodes}
            if not any(nid in own_ids for nid in node_ids):
                raise _practice_error(
                    "所选知识点不存在或没有可用题", 422, "NO_QUESTIONS",
                    {"available": _available_ranges(domains), "syllabus_id": syllabus_id},
                )

        node_plan, domain_targets, picked_domains, picked_nodes = _plan_counts(
            domains, domain_codes, node_ids, count
        )
        if not picked_domains:
            raise _practice_error(
                "所选范围没有可用题目，请调整知识域或知识点", 422, "NO_QUESTIONS",
                {"available": _available_ranges(domains), "syllabus_id": syllabus_id},
            )

        pools = _candidate_pools(conn, [n["id"] for n in picked_nodes], types)
        node_meta = {}
        for domain in picked_domains:
            for node in domain["nodes"]:
                node_meta[node["id"]] = {
                    "node": node, "domain": domain,
                    "d_order": domain["sort_order"], "n_order": node["sort_order"],
                    "remaining": {"single": 0, "multiple": 0},
                }
        candidate_total = 0
        for nid, meta in node_meta.items():
            pool = pools.get(nid, {"single": [], "multiple": []})
            meta["remaining"]["single"] = len(pool.get("single") or [])
            meta["remaining"]["multiple"] = len(pool.get("multiple") or [])
            candidate_total += meta["remaining"]["single"] + meta["remaining"]["multiple"]
        if candidate_total <= 0:
            raise _practice_error(
                "所选范围没有可用题目，请调整知识域、知识点或题型", 422, "NO_QUESTIONS",
                {"available": _available_ranges(domains), "syllabus_id": syllabus_id},
            )

        allowed_types = ("single", "multiple") if types == "mixed" else (types,)
        type_target = {"single": 0, "multiple": 0}
        if types == "mixed":
            s_weight = _int(syl.get("single_count"))
            m_weight = _int(syl.get("multiple_count"))
            if s_weight <= 0 and m_weight <= 0:
                s_weight, m_weight = 7, 3
            elif s_weight <= 0:
                m_weight = max(m_weight, 1)
            elif m_weight <= 0:
                s_weight = max(s_weight, 1)
            split = split_by_weight(count, ["single", "multiple"],
                                    lambda t: s_weight if t == "single" else m_weight)
            type_target = {"single": split.get("single", 0), "multiple": split.get("multiple", 0)}
        drawn = {"single": 0, "multiple": 0}
        selected: list[dict] = []

        def take(node_id: int, forced: Optional[str] = None) -> Optional[str]:
            """从节点池取一题，返回题型；无题可取而返回 None。"""
            pool = pools.get(node_id) or {}
            meta = node_meta[node_id]
            choices = [forced] if forced else list(allowed_types)
            available = [t for t in choices if meta["remaining"].get(t, 0) > 0]
            if not available:
                return None
            if forced or len(available) == 1:
                qtype = available[0]
            else:
                # mixed：优先补足与大纲比例差距更大的题型
                deficits = {t: type_target.get(t, 0) - drawn.get(t, 0) for t in available}
                positive = [t for t in available if deficits[t] > 0]
                if positive:
                    qtype = max(positive, key=lambda t: (deficits[t], meta["remaining"][t]))
                else:
                    qtype = max(available, key=lambda t: meta["remaining"][t])
            qid = pool[qtype].pop()
            meta["remaining"][qtype] -= 1
            drawn[qtype] += 1
            return qtype, qid

        def record(node_id: int, qid: int, qtype: str) -> None:
            meta = node_meta[node_id]
            selected.append({
                "node_id": node_id, "question_id": qid, "type": qtype,
                "domain_code": meta["domain"]["code"],
                "d_order": meta["d_order"], "n_order": meta["n_order"],
            })

        # 第一步：按节点目标题数抽题
        for domain in picked_domains:
            for node in domain["nodes"]:
                target = node_plan.get(node["id"], 0)
                if target <= 0:
                    continue
                got = 0
                while got < target:
                    picked = take(node["id"])
                    if not picked:
                        break
                    qtype, qid = picked
                    record(node["id"], qid, qtype)
                    got += 1

        # 第二步：余量回填（按节点配额从大到小补给还有余题的节点）
        shortage = count - len(selected)
        if shortage > 0:
            order_nodes = sorted(
                node_meta.items(),
                key=lambda kv: (-_int(kv[1]["node"]["quota"]), kv[1]["d_order"], kv[1]["n_order"], kv[0]),
            )
            for nid, meta in order_nodes:
                while shortage > 0:
                    picked = take(nid)
                    if not picked:
                        break
                    qtype, qid = picked
                    record(nid, qid, qtype)
                    shortage -= 1

        if not selected:
            raise _practice_error(
                "所选范围没有可用题目，请调整知识域、知识点或题型", 422, "NO_QUESTIONS",
                {"available": _available_ranges(domains), "syllabus_id": syllabus_id},
            )

        # 主题库：关联的已发布题库中题量最大者
        bank = _theme_bank(conn, syllabus_id)

        # 排序：知识域 sort_order → 节点 sort_order → 题号
        # 先按 知识域 → 节点 → 题号 稳定排序，保证统计口径与题目覆盖结构一致；
        # 再对最终题目顺序做随机打乱：否则题号升序会让同一知识域的题总连在一起、
        # 且每次呈现顺序固定，给用户"抽题不随机"的观感。抽哪些题本就随机，
        # 这里只调整呈现顺序，不影响覆盖面、题型比例与 scope_json 统计。
        selected.sort(key=lambda item: (item["d_order"], item["n_order"], item["question_id"]))
        question_ids = [item["question_id"] for item in selected]
        random.SystemRandom().shuffle(question_ids)

        applied = {d["code"]: 0 for d in picked_domains}
        for item in selected:
            applied[item["domain_code"]] = applied.get(item["domain_code"], 0) + 1
        shortfall: dict[str, Any] = {}
        for d in picked_domains:
            shortfall[d["code"]] = max(0, _int(domain_targets.get(d["code"], 0)) - applied.get(d["code"], 0))
        type_gap = {"single": 0, "multiple": 0}
        if types == "mixed":
            for t in ("single", "multiple"):
                type_gap[t] = max(0, _int(type_target.get(t, 0)) - drawn.get(t, 0))
        shortfall["type_gap"] = type_gap

        actual_total = len(question_ids)
        duration = _scope_duration(bank, syl, actual_total)
        scope_json = {
            "type": "syllabus",
            "syllabus_id": syllabus_id,
            "syllabus_version": syl.get("version") or "",
            "cert_path": cert_path_value,
            "domain_codes": domain_codes,
            "node_ids": node_ids,
            "count": count,
            "types": types,
            "applied": applied,
            "shortfall": shortfall,
            "total": actual_total,
            "by_type": {"single": drawn["single"], "multiple": drawn["multiple"]},
            "duration_minutes": duration,
            "theme_bank_id": _int(bank["id"]) if bank else 0,
        }
        return {
            "syllabus": {
                "id": syllabus_id, "version": syl.get("version") or "",
                "exam_code": syl.get("exam_code") or "",
                "duration_minutes": _int(syl.get("duration_minutes")),
            },
            "bank": bank,
            "bank_id": _int(bank["id"]) if bank else 0,
            "syllabus_id": syllabus_id,
            "question_ids": question_ids,
            "scope_json": scope_json,
            "duration_minutes": duration,
            "total": actual_total,
        }
    finally:
        conn.close()


def _available_ranges(domains: list[dict]) -> dict:
    """可选范围摘要：随 NO_QUESTIONS 错误一起下发，便于前端提示。"""
    items = []
    total = 0
    for domain in domains:
        nodes = [
            {"id": n["id"], "code": n["code"], "name": n["name"], "question_count": n["question_count"]}
            for n in domain["nodes"] if n["question_count"] > 0
        ]
        count = sum(n["question_count"] for n in domain["nodes"])
        total += count
        items.append({
            "code": domain["code"], "name": domain["name"], "weight": domain["weight"],
            "question_count": count, "nodes": nodes,
        })
    return {"total": total, "domains": items}


def _scope_duration(bank: Optional[dict], syl: dict, actual_total: int) -> int:
    """场次时长：主题库时长按题量等比折算，最低 5 分钟，不超过大纲时长。"""
    actual = max(1, int(actual_total))
    bank = bank or {}
    base_duration = _int(bank.get("duration_minutes"))
    bank_total = _int(bank.get("total_questions"))
    if base_duration > 0 and bank_total > 0:
        duration = int(round(base_duration * actual / float(bank_total)))
    elif base_duration > 0:
        duration = base_duration
    else:
        duration = 20
    duration = max(5, duration)
    syl_duration = _int(syl.get("duration_minutes"))
    if syl_duration > 0:
        duration = min(duration, syl_duration)
    return max(1, duration)
