"""首页顶部广告位当前展示的每日名言。

规则（对应 PRD-HOME-V2 v2.2）：
- 按服务端自然日选择，同一天所有用户看到同一条；
- 使用日期 + 固定盐值做稳定哈希，避免每个请求随机变化；
- 次日 00:00 自动切换；
- 若命中昨天同一条，则顺延到下一条；
- 对外暴露统一的 slot 契约，未来可把 slot_type 换成 ``ad`` 而不改前端容器。
"""
from __future__ import annotations

import hashlib
from datetime import date, timedelta

SITE_SLOGAN = "一题一分，每天更进一步"
SLOT_ID = "home_top_slot"

QUOTES = [
    {"content": "不积跬步，无以至千里。", "author": "荀子", "source": "《劝学》"},
    {"content": "千里之行，始于足下。", "author": "老子", "source": "《道德经》"},
    {"content": "业精于勤，荒于嬉；行成于思，毁于随。", "author": "韩愈", "source": "《进学解》"},
    {"content": "学不可以已。", "author": "荀子", "source": "《劝学》"},
    {"content": "温故而知新，可以为师矣。", "author": "《论语》", "source": "为政篇"},
    {"content": "知之为知之，不知为不知，是知也。", "author": "《论语》", "source": "为政篇"},
    {"content": "天行健，君子以自强不息。", "author": "《周易》", "source": "乾卦"},
    {"content": "路漫漫其修远兮，吾将上下而求索。", "author": "屈原", "source": "《离骚》"},
    {"content": "纸上得来终觉浅，绝知此事要躬行。", "author": "陆游", "source": "《冬夜读书示子聿》"},
    {"content": "苟日新，日日新，又日新。", "author": "《礼记》", "source": "大学篇"},
    {"content": "锲而不舍，金石可镂。", "author": "荀子", "source": "《劝学》"},
    {"content": "欲穷千里目，更上一层楼。", "author": "王之涣", "source": "《登鹳雀楼》"},
    {"content": "明日复明日，明日何其多。", "author": "文嘉", "source": "《明日歌》"},
    {"content": "少壮不努力，老大徒伤悲。", "author": "汉乐府", "source": "《长歌行》"},
]


def _attribution(item: dict) -> str:
    author = str(item.get("author") or "").strip()
    source = str(item.get("source") or "").strip()
    if author and source:
        if source.startswith("《") or source.startswith("篇") or author in source:
            return f"{author}{source}"
        return f"{author} · {source}"
    return author or source or "佚名"


def _index_for(day: date, salt: str = "daily-quiz-home-top-slot-v1") -> int:
    seed = f"{day.isoformat()}|{salt}".encode("utf-8")
    return int.from_bytes(hashlib.sha256(seed).digest()[:8], "big")


def quote_for(day: date | None = None) -> dict:
    """返回指定日期的当日名言；不依赖数据库，也不会因进程重启变化。"""
    day = day or date.today()
    items = QUOTES or [{"content": SITE_SLOGAN, "author": "认证题库网", "source": ""}]
    index = _index_for(day) % len(items)
    yesterday = _index_for(day - timedelta(days=1)) % len(items)
    if len(items) > 1 and index == yesterday:
        index = (index + 1) % len(items)
    item = items[index]
    return {
        "content": item["content"],
        "author": item.get("author", ""),
        "source": item.get("source", ""),
        "attribution": _attribution(item),
    }


def slot_payload(day: date | None = None) -> dict:
    """首页顶部广告位返回结构；当前由名言占位。"""
    day = day or date.today()
    quote = quote_for(day)
    return {
        "slot_id": SLOT_ID,
        "slot_type": "quote",
        "content": quote["content"],
        "author": quote["author"],
        "source": quote["source"],
        "attribution": quote["attribution"],
        "date": day.isoformat(),
        "slogan": SITE_SLOGAN,
    }
