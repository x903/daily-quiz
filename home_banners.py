"""首页顶部广告 Banner 与统一 slot 契约（PRD-HOME-V2 v2.3）。

职责：
- ``resolve_slot()``：广告优先、名言兜底，返回前台统一的 ``home_top_slot`` 内容；
- 后台 CRUD：新增 / 编辑 / 启停 / 删除广告，含图片类型与大小校验；
- 图片落在 ``static/uploads/banners``，服务端重命名后通过 Flask 静态路由访问。

前台只消费 ``slot_type`` 与展示字段；``slot_id`` / ``home_top_slot`` 等内部标识
仅存在于接口与代码中，不得渲染到页面（FR-17）。
"""
from __future__ import annotations

import hashlib
import io
import re
import time
import uuid
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlsplit

import db
import daily_quote
import models

SLOT_ID = daily_quote.SLOT_ID
SITE_SLOGAN = daily_quote.SITE_SLOGAN

UPLOAD_DIR = Path(__file__).resolve().parent / "static" / "uploads" / "banners"
PUBLIC_PREFIX = "/static/uploads/banners/"

MAX_BYTES = 500 * 1024
ALLOWED_EXT = {"jpg", "jpeg", "png", "webp"}
_MIME_BY_EXT = {
    "jpg": "image/jpeg", "jpeg": "image/jpeg",
    "png": "image/png", "webp": "image/webp",
}

# slot 结果缓存：后台写操作后立即失效；60 秒内重复请求不查库。
_CACHE_TTL = 60.0
_cache: dict[str, tuple[float, dict]] = {}

# 优先级高于 0 的启用广告；同一时刻只展示优先级最高的 1 条。
_ACTIVE_SQL = """
SELECT * FROM home_banners
WHERE slot_id = ? AND status = 'enabled'
  AND (valid_from = '' OR valid_from <= ?)
  AND (valid_to = '' OR valid_to >= ?)
ORDER BY priority DESC, updated_at DESC, id DESC
LIMIT 1
"""


class BannerError(Exception):
    """广告位业务异常；``status`` 为建议 HTTP 状态码，``code`` 为业务码。"""

    def __init__(self, message: str, status: int = 400, code: str = "VALIDATION") -> None:
        super().__init__(message)
        self.message = message
        self.status = status
        self.code = code


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _conn() -> db.Connection:
    return models.get_conn()


def _as_dict(row) -> dict:
    return dict(row) if row is not None else {}


def _str(value, limit: int = 0) -> str:
    text = str(value or "").strip()
    return text[:limit] if limit else text


def _int(value, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def invalidate() -> None:
    """后台新增/编辑/启停/删除后立即失效 slot 缓存。"""
    _cache.clear()


def _cache_get(key: str):
    hit = _cache.get(key)
    if not hit:
        return None
    stamp, value = hit
    if time.time() - stamp > _CACHE_TTL:
        _cache.pop(key, None)
        return None
    return value


def _cache_set(key: str, value: dict) -> None:
    _cache[key] = (time.time(), value)


# ---------------------------------------------------------------------------
# 图片上传
# ---------------------------------------------------------------------------

def _image_kind(data: bytes) -> str | None:
    """按文件头识别真实图片类型，防止改后缀上传可执行文件。"""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def save_upload(file_storage, *, max_bytes: int = MAX_BYTES) -> str:
    """校验并保存上传图片，返回可公开访问的 URL。

    file_storage 为 ``werkzeug.datastructures.FileStorage``；文件头与扩展名必须
    一致，超限或非图片抛 ``BannerError``。
    """
    if file_storage is None:
        raise BannerError("请选择要上传的广告图片", code="IMAGE_REQUIRED")
    filename = _str(getattr(file_storage, "filename", ""), 200)
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXT:
        raise BannerError("仅支持 JPG / PNG / WebP 格式的图片", code="IMAGE_TYPE")

    stream = file_storage.stream
    stream.seek(0)
    data = stream.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise BannerError("图片大小不能超过 500KB", code="IMAGE_TOO_LARGE")
    kind = _image_kind(data)
    if not kind or kind != ("jpg" if ext == "jpeg" else ext):
        raise BannerError("图片内容与文件类型不一致", code="IMAGE_CONTENT")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    name = f"ad_{int(time.time())}_{uuid.uuid4().hex[:10]}.{kind}"
    (UPLOAD_DIR / name).write_bytes(data)
    return PUBLIC_PREFIX + name


def _safe_link(url: str) -> str:
    """只允许站内相对路径或白名单域名，防止管理员误填钓鱼外链。"""
    url = _str(url, 500)
    if not url:
        return ""
    if url.startswith("/") and not url.startswith("//"):
        return url
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise BannerError("跳转链接必须是站内路径或完整的 http(s) 地址", code="LINK_INVALID")
    allowed: set[str] = set()
    import os
    for raw in (os.environ.get("SITE_BASE_URL", ""), os.environ.get("CSRF_TRUSTED_ORIGINS", "")):
        for item in str(raw or "").split(","):
            origin = urlsplit(item.strip())
            if origin.scheme and origin.netloc:
                allowed.add(origin.netloc.lower())
    host = (parts.netloc or "").lower()
    host_only = host.split(":", 1)[0]
    if host not in allowed and host_only not in {x.split(":", 1)[0] for x in allowed}:
        raise BannerError("跳转链接域名不在白名单内", code="LINK_HOST")
    return url


def _normalize(payload: dict, *, partial: bool = False) -> dict:
    """把后台提交字段归一化为入库数据；partial=True 时只保留出现的字段。"""
    values: dict = {}
    simple = {
        "name": 100, "image_url": 512, "title": 200, "subtitle": 200,
        "cta_text": 50, "link_url": 512,
    }
    for key, limit in simple.items():
        if key in payload or not partial:
            values[key] = _str(payload.get(key, ""), limit)
    if "priority" in payload or not partial:
        values["priority"] = _int(payload.get("priority", 0))
    if "status" in payload or not partial:
        status = _str(payload.get("status", "disabled")).lower()
        values["status"] = status if status in ("enabled", "disabled") else "disabled"
    for key in ("valid_from", "valid_to"):
        if key in payload or not partial:
            values[key] = _normalize_time(payload.get(key))
    if not partial and not values.get("name"):
        raise BannerError("请填写广告名称", code="NAME_REQUIRED")
    if not partial and not values.get("image_url"):
        raise BannerError("请上传广告图片", code="IMAGE_REQUIRED")
    if "link_url" in values:
        values["link_url"] = _safe_link(values["link_url"])
    if values.get("valid_from") and values.get("valid_to"):
        if values["valid_from"] > values["valid_to"]:
            raise BannerError("生效时间不能晚于失效时间", code="TIME_RANGE")
    return values


def _normalize_time(value) -> str:
    text = _str(value, 19).replace("T", " ")
    if not text:
        return ""
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        text += " 00:00:00"
    elif re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}", text):
        text += ":00"
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}", text):
        raise BannerError("时间格式应为 YYYY-MM-DD HH:MM:SS", code="TIME_INVALID")
    try:
        datetime.strptime(text, "%Y-%m-%d %H:%M:%S")
    except ValueError as exc:
        raise BannerError("时间值无效", code="TIME_INVALID") from exc
    return text


# ---------------------------------------------------------------------------
# 后台 CRUD
# ---------------------------------------------------------------------------

def admin_list(*, status: str = "", page: int = 1, page_size: int = 20) -> dict:
    conn = _conn()
    try:
        where, args = " WHERE 1 = 1 ", []
        if status in ("enabled", "disabled"):
            where += " AND status = ? "
            args.append(status)
        total = int(conn.execute(
            "SELECT COUNT(*) AS n FROM home_banners" + where, tuple(args)
        ).fetchone()["n"])
        offset = max(0, (page - 1) * page_size)
        rows = conn.execute(
            "SELECT * FROM home_banners" + where + " ORDER BY priority DESC, id DESC LIMIT ? OFFSET ?",
            tuple(args) + (page_size, offset),
        ).fetchall()
        now = _now()
        items = []
        for row in rows:
            item = _as_dict(row)
            item["active"] = bool(
                item.get("status") == "enabled"
                and (not item.get("valid_from") or item["valid_from"] <= now)
                and (not item.get("valid_to") or item["valid_to"] >= now)
            )
            items.append(item)
        return {
            "items": items, "total": total, "page": page, "page_size": page_size,
            "pages": (total + page_size - 1) // page_size,
        }
    finally:
        conn.close()


def get_detail(banner_id: int) -> dict:
    conn = _conn()
    try:
        row = conn.execute("SELECT * FROM home_banners WHERE id = ?", (int(banner_id),)).fetchone()
    finally:
        conn.close()
    if not row:
        raise BannerError("广告不存在", status=404, code="NOT_FOUND")
    return _as_dict(row)


def create_banner(payload: dict, operator_id: int = 0) -> dict:
    values = _normalize(payload)
    now = _now()
    conn = _conn()
    try:
        cur = conn.execute(
            "INSERT INTO home_banners "
            "(slot_id, name, image_url, title, subtitle, cta_text, link_url, priority, "
            "status, valid_from, valid_to, created_by, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (SLOT_ID, values["name"], values["image_url"], values["title"],
             values["subtitle"], values["cta_text"], values["link_url"],
             values["priority"], values["status"], values["valid_from"],
             values["valid_to"], int(operator_id), now, now),
        )
        banner_id = int(cur.lastrowid)
        conn.commit()
    finally:
        conn.close()
    invalidate()
    return get_detail(banner_id)


def update_banner(banner_id: int, payload: dict) -> dict:
    values = _normalize(payload, partial=True)
    get_detail(banner_id)
    if values:
        assignments = ", ".join(f"{key} = ?" for key in values)
        conn = _conn()
        try:
            conn.execute(
                f"UPDATE home_banners SET {assignments}, updated_at = ? WHERE id = ?",
                tuple(values.values()) + (_now(), int(banner_id)),
            )
            conn.commit()
        finally:
            conn.close()
    invalidate()
    return get_detail(banner_id)


def set_status(banner_id: int, status: str) -> dict:
    if status not in ("enabled", "disabled"):
        raise BannerError("状态只能是 enabled / disabled", code="STATUS_INVALID")
    return update_banner(banner_id, {"status": status})


def delete_banner(banner_id: int) -> None:
    get_detail(banner_id)
    conn = _conn()
    try:
        conn.execute("DELETE FROM home_banners WHERE id = ?", (int(banner_id),))
        conn.commit()
    finally:
        conn.close()
    invalidate()


# ---------------------------------------------------------------------------
# 统一 slot 契约：广告优先，名言兜底
# ---------------------------------------------------------------------------

def _active_banner(conn: db.Connection, now: str) -> dict:
    row = conn.execute(_ACTIVE_SQL, (SLOT_ID, now, now)).fetchone()
    return _as_dict(row)


def resolve_slot(*, day: date | None = None, force: bool = False) -> dict:
    """返回首页顶部栏位内容；优先广告，无生效广告时回退每日名言。"""
    day = day or date.today()
    cache_key = f"slot:{day.isoformat()}"
    if not force:
        cached = _cache_get(cache_key)
        if cached:
            return dict(cached)

    conn = _conn()
    try:
        banner = _active_banner(conn, _now())
    finally:
        conn.close()

    if banner:
        result = {
            "slot_id": SLOT_ID,
            "slot_type": "ad",
            "banner_id": int(banner["id"]),
            "image_url": banner.get("image_url", ""),
            "title": banner.get("title", ""),
            "subtitle": banner.get("subtitle", ""),
            "cta_text": banner.get("cta_text", ""),
            "link_url": banner.get("link_url", ""),
            "slogan": SITE_SLOGAN,
        }
    else:
        result = dict(daily_quote.slot_payload(day))
        result["slot_type"] = "quote"
    _cache_set(cache_key, result)
    return dict(result)
