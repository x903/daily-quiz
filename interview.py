"""运维面试题库：方向聚合、题目列表、答案读取、自评与复习计划。

模块边界
--------
- 题库来自 ``question_banks``（``bank_mode='interview'``），通过
  ``cert_path='interview/<direction>'`` 归属方向；题量为 0 的方向由页面
  显示「题库建设中」。
- 题目在 ``bank_questions`` 中 ``type='open'``，参考答案存 ``answer_md``，
  关键点 / 追问存 JSON 数组列；``explanation`` 复用作考点文案（列表展示
  ``tops`` 用）。
- 自评在 ``interview_ratings``：``(user_id, question_id)`` 唯一，只保留最新
  一次 rating，``rating_count`` 累计自评次数；复习间隔 1 / 3 / 30 天。

安全边界
--------
公开列表与详情永远不返回 ``answer_md`` / ``key_points`` / ``follow_ups``；
答案唯一出口是 :func:`reveal_answer`，由 ``interview_api`` 先校验登录。
"""
from __future__ import annotations

import json
import random
from datetime import datetime, timedelta
from typing import Optional

import catalog
import db
import models

# 自评三档 → 下次复习间隔（天）
RATING_INTERVALS = {1: 1, 2: 3, 3: 30}
RATING_LABELS = {1: "没答上来", 2: "答得模糊", 3: "答得清楚"}
FILTERS = ("all", "unmastered", "due")
MAX_PAGE_SIZE = 200
TIME_FMT = "%Y-%m-%d %H:%M:%S"


class InterviewError(Exception):
    """业务异常：由接口层转换为统一 JSON 错误。"""

    def __init__(self, message: str, status: int = 400, code: str = "",
                 extra: Optional[dict] = None):
        super().__init__(message)
        self.message = message
        self.status = status
        self.code = code
        self.extra = extra or {}


def _now() -> datetime:
    return datetime.now()


def _fmt(value: datetime) -> str:
    return value.strftime(TIME_FMT)


def _conn():
    return models.get_conn()


def _json_list(raw) -> list:
    if isinstance(raw, list):
        return raw
    try:
        value = json.loads(raw or "[]")
    except (TypeError, ValueError):
        return []
    return value if isinstance(value, list) else []


def _tops(explanation: str) -> list[str]:
    """把考点原文（如「排障 / Pod 生命周期」）拆成列表。"""
    text = str(explanation or "").strip()
    if not text:
        return []
    for sep in ("、", ",", "，", "；", ";"):
        text = text.replace(sep, "/")
    return [part.strip() for part in text.split("/") if part.strip()][:6]


def direction_path(slug: str) -> str:
    return f"interview/{slug}"


def _direction_or_404(slug: str) -> dict:
    leaf = catalog.get_interview_direction((slug or "").strip())
    if not leaf:
        raise InterviewError("面试方向不存在", 404, "NOT_FOUND")
    return leaf


# ---------------------------------------------------------------------------
# 查询辅助
# ---------------------------------------------------------------------------

def _question_rows(conn, slug: str) -> list[dict]:
    """某方向下已发布面试题库的 active 问答题。"""
    rows = conn.execute(
        "SELECT bq.*, b.cert_path AS cert_path, b.name AS bank_name "
        "FROM bank_questions bq JOIN question_banks b ON b.id = bq.bank_id "
        "WHERE b.cert_path = ? AND b.bank_mode = 'interview' "
        "AND b.status = 'published' AND bq.status = 'active' AND bq.type = 'open' "
        "ORDER BY bq.sort_order, bq.id",
        (direction_path(slug),),
    ).fetchall()
    return [dict(r) for r in rows]


def _question_with_bank(conn, question_id: int) -> Optional[dict]:
    row = conn.execute(
        "SELECT bq.*, b.cert_path AS cert_path, b.name AS bank_name, "
        "b.status AS bank_status, b.bank_mode AS bank_mode "
        "FROM bank_questions bq JOIN question_banks b ON b.id = bq.bank_id "
        "WHERE bq.id = ? AND bq.status = 'active' AND bq.type = 'open' "
        "AND b.bank_mode = 'interview' AND b.status = 'published'",
        (int(question_id),),
    ).fetchone()
    return dict(row) if row else None


def _slug_from_path(path: str) -> str:
    value = str(path or "")
    return value.split("/", 1)[1] if value.startswith("interview/") else ""


def _ratings_for_questions(conn, user_id: int, question_ids: list[int]) -> dict[int, dict]:
    if not user_id or not question_ids:
        return {}
    marks = ",".join("?" for _ in question_ids)
    rows = conn.execute(
        f"SELECT * FROM interview_ratings WHERE user_id = ? AND question_id IN ({marks})",
        (int(user_id), *[int(q) for q in question_ids]),
    ).fetchall()
    return {int(r["question_id"]): dict(r) for r in rows}


def _question_item(row: dict, rating: Optional[dict] = None) -> dict:
    """公开题目项：绝不包含答案字段。"""
    return {
        "id": int(row["id"]),
        "question": row["question"],
        "level": row.get("difficulty") or "中等",
        "tops": _tops(row.get("explanation") or ""),
        "rating": int(rating["rating"]) if rating else 0,
        "next_review_at": (rating.get("next_review_at") or "") if rating else "",
    }


# ---------------------------------------------------------------------------
# 方向聚合与进度
# ---------------------------------------------------------------------------

def _direction_stats(conn, slug: str, user_id: int) -> dict:
    rows = _question_rows(conn, slug)
    total = len(rows)
    stats = {
        "total": total,
        "rated": 0,
        "mastered": 0,
        "vague": 0,
        "failed": 0,
        "due": 0,
        "mastery": 0.0,
    }
    if not user_id or not total:
        return stats
    ids = [int(r["id"]) for r in rows]
    ratings = _ratings_for_questions(conn, int(user_id), ids)
    now = _fmt(_now())
    for rating_row in ratings.values():
        rating = int(rating_row.get("rating") or 0)
        if rating <= 0:
            continue
        stats["rated"] += 1
        if rating == 3:
            stats["mastered"] += 1
        elif rating == 2:
            stats["vague"] += 1
        elif rating == 1:
            stats["failed"] += 1
        next_at = str(rating_row.get("next_review_at") or "")
        if next_at and next_at <= now:
            stats["due"] += 1
    # 掌握度分母用方向总题数（不是已自评数），避免「刷 3 题全对 = 100%」
    stats["mastery"] = round(stats["mastered"] / total * 100, 1)
    return stats


def directions_payload(user_id: int = 0) -> list[dict]:
    """全部面试方向（含当前用户进度）；游客的 mastered / due / mastery 恒为 0。"""
    conn = _conn()
    try:
        items = []
        for leaf in catalog.interview_leaves():
            slug = leaf["direction_slug"]
            stats = _direction_stats(conn, slug, int(user_id or 0))
            topics = [
                part.strip()
                for part in str(leaf.get("topics") or "").replace("、", "/").split("/")
                if part.strip()
            ]
            items.append({
                "slug": slug,
                "name": leaf["direction_name"],
                "cert_path": direction_path(slug),
                "summary": leaf.get("summary") or "",
                "level": leaf.get("difficulty") or "进阶",
                "tops": topics[:4],
                "total": stats["total"],
                "rated": stats["rated"],
                "mastered": stats["mastered"],
                "mastery": stats["mastery"],
                "due": stats["due"],
            })
        return items
    finally:
        conn.close()


def progress(slug: str, user_id: int) -> dict:
    """某方向的个人进度（需登录，调用方负责鉴权）。"""
    _direction_or_404(slug)
    conn = _conn()
    try:
        return _direction_stats(conn, slug, int(user_id))
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 题目列表 / 详情 / 答案
# ---------------------------------------------------------------------------

def _priority(item: dict, now_text: str) -> int:
    """组卷优先级：到期复习(0) → 未自评(1) → 已自评按 rating 升序(3/4/5)。"""
    rating = int(item.get("rating") or 0)
    next_at = str(item.get("next_review_at") or "")
    if rating and next_at and next_at <= now_text:
        return 0
    if not rating:
        return 1
    return 2 + rating


def list_questions(
    slug: str,
    user_id: int = 0,
    page: int = 1,
    page_size: int = 20,
    filter_: str = "all",
) -> dict:
    """方向题目列表（不含答案）。

    排序规则见需求 8.3：先随机打散，再按「到期 → 未自评 → rating 升序」
    稳定排序，**洗牌在分页之前**，避免只有前若干题永远被抽到。
    """
    _direction_or_404(slug)
    filter_ = (filter_ or "all").strip().lower()
    if filter_ not in FILTERS:
        filter_ = "all"
    try:
        page = max(1, int(page))
    except (TypeError, ValueError):
        page = 1
    try:
        page_size = max(1, min(MAX_PAGE_SIZE, int(page_size)))
    except (TypeError, ValueError):
        page_size = 20

    conn = _conn()
    try:
        rows = _question_rows(conn, slug)
        ratings = _ratings_for_questions(
            conn, int(user_id or 0), [int(r["id"]) for r in rows]
        )
    finally:
        conn.close()

    now_text = _fmt(_now())
    items = []
    for row in rows:
        item = _question_item(row, ratings.get(int(row["id"])))
        item["_priority"] = _priority(item, now_text)
        items.append(item)

    if filter_ == "unmastered":
        items = [it for it in items if int(it["rating"]) != 3]
    elif filter_ == "due":
        items = [it for it in items if it["_priority"] == 0]

    random.SystemRandom().shuffle(items)
    items.sort(key=lambda it: it["_priority"])
    total = len(items)
    start = (page - 1) * page_size
    page_items = items[start:start + page_size]
    out = []
    for offset, item in enumerate(page_items):
        item.pop("_priority", None)
        item["index"] = start + offset + 1
        out.append(item)
    return {"items": out, "total": total, "page": page, "page_size": page_size}


def get_question(question_id: int, user_id: int = 0) -> dict:
    """单题（不含答案），带同方向相关题目。"""
    conn = _conn()
    try:
        row = _question_with_bank(conn, question_id)
        if not row:
            raise InterviewError("题目不存在", 404, "NOT_FOUND")
        slug = _slug_from_path(row.get("cert_path") or "")
        rating = None
        if user_id:
            found = conn.execute(
                "SELECT * FROM interview_ratings WHERE user_id = ? AND question_id = ?",
                (int(user_id), int(question_id)),
            ).fetchone()
            rating = dict(found) if found else None
        related_rows = conn.execute(
            "SELECT bq.id, bq.question FROM bank_questions bq "
            "JOIN question_banks b ON b.id = bq.bank_id "
            "WHERE b.cert_path = ? AND b.bank_mode = 'interview' "
            "AND b.status = 'published' AND bq.status = 'active' AND bq.type = 'open' "
            "AND bq.id <> ? ORDER BY bq.sort_order, bq.id LIMIT 5",
            (row.get("cert_path") or direction_path(slug), int(question_id)),
        ).fetchall()
    finally:
        conn.close()
    item = _question_item(row, rating)
    item["slug"] = slug
    item["related"] = [
        {"id": int(r["id"]), "question": r["question"]} for r in related_rows
    ]
    return item


def reveal_answer(question_id: int) -> dict:
    """按题目 id 取参考答案（唯一答案出口，调用方必须已校验登录）。"""
    conn = _conn()
    try:
        row = _question_with_bank(conn, question_id)
    finally:
        conn.close()
    if not row:
        raise InterviewError("题目不存在", 404, "NOT_FOUND")
    return {
        "question_id": int(row["id"]),
        "answer_md": row.get("answer_md") or "",
        "key_points": _json_list(row.get("key_points")),
        "follow_ups": _json_list(row.get("follow_ups")),
    }


# ---------------------------------------------------------------------------
# 自评与复习计划
# ---------------------------------------------------------------------------

def rate_question(user_id: int, question_id: int, rating) -> dict:
    """记录一次自评（幂等 upsert），返回最新复习时间与方向掌握度。

    同一 ``(user_id, question_id)`` 只保留一行：``rating`` 与
    ``next_review_at`` 以最新一次为准，``rating_count`` 自增；不使用
    「先查再写」的裸逻辑，插入冲突时退化为更新。
    """
    try:
        rating_value = int(rating)
    except (TypeError, ValueError):
        rating_value = 0
    if rating_value not in RATING_INTERVALS:
        raise InterviewError("rating 只能是 1（没答上来）/ 2（答得模糊）/ 3（答得清楚）",
                             400, "VALIDATION")

    conn = _conn()
    try:
        row = _question_with_bank(conn, question_id)
        if not row:
            raise InterviewError("题目不存在", 404, "NOT_FOUND")
        now = _now()
        now_text = _fmt(now)
        next_text = _fmt(now + timedelta(days=RATING_INTERVALS[rating_value]))
        existing = conn.execute(
            "SELECT id FROM interview_ratings WHERE user_id = ? AND question_id = ?",
            (int(user_id), int(question_id)),
        ).fetchone()
        if existing:
            conn.execute(
                "UPDATE interview_ratings SET rating = ?, rating_count = rating_count + 1, "
                "last_rated_at = ?, next_review_at = ?, bank_id = ? WHERE id = ?",
                (rating_value, now_text, next_text, int(row["bank_id"]), int(existing["id"])),
            )
        else:
            try:
                conn.execute(
                    "INSERT INTO interview_ratings (user_id, question_id, bank_id, rating, "
                    "rating_count, last_rated_at, next_review_at) VALUES (?, ?, ?, ?, 1, ?, ?)",
                    (int(user_id), int(question_id), int(row["bank_id"]),
                     rating_value, now_text, next_text),
                )
            except db.IntegrityError:
                # 并发下另一请求刚插入同一 (user_id, question_id)：退化为更新
                conn.execute(
                    "UPDATE interview_ratings SET rating = ?, rating_count = rating_count + 1, "
                    "last_rated_at = ?, next_review_at = ?, bank_id = ? "
                    "WHERE user_id = ? AND question_id = ?",
                    (rating_value, now_text, next_text, int(row["bank_id"]),
                     int(user_id), int(question_id)),
                )
        conn.commit()
        slug = _slug_from_path(row.get("cert_path") or "")
        stats = _direction_stats(conn, slug, int(user_id)) if slug else {"mastery": 0.0}
    finally:
        conn.close()
    return {
        "question_id": int(question_id),
        "rating": rating_value,
        "next_review_at": next_text,
        "mastery": stats["mastery"],
    }
