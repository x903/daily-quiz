"""运维面试题库用户端接口（前缀 /api/interview）。

接口清单（与需求 v1.1 第七节一一对应）：
    GET  /api/interview/directions                    方向列表 + 个人进度（公开）
    GET  /api/interview/questions?slug=&page=&page_size=&filter=   题目列表（公开，不含答案）
    GET  /api/interview/questions/<int:qid>           单题详情（公开，不含答案）
    POST /api/interview/questions/<int:qid>/reveal    展开参考答案（登录）
    POST /api/interview/ratings                       记录自评（登录）
    GET  /api/interview/progress?slug=                方向学习进度（登录）

安全边界
--------
- 公开接口只返回题干、考点、难度与我的自评状态，**永不包含**
  ``answer_md`` / ``key_points`` / ``follow_ups``。
- 答案唯一出口是 ``POST /questions/<qid>/reveal``，由
  ``security.api_login_required`` 做登录校验，未登录 401 并带服务端生成的
  ``login_url``（``next`` 指向来源页或 ``/interview/<slug>/practice?q=<qid>``）。
- 写接口沿用全局 ``csrf`` 校验（Origin / Referer / Sec-Fetch-Site）。
"""
from __future__ import annotations

from functools import wraps

from flask import Blueprint, jsonify, request

import captcha
import catalog
import interview
import security

bp = Blueprint("interview_api", __name__, url_prefix="/api/interview")

# 同一用户 1 分钟内最多展开答案 60 次
REVEAL_RATE_LIMIT = 60
REVEAL_RATE_WINDOW = 60


def action(view):
    """统一异常 → JSON；视图返回 dict 时自动 jsonify。"""

    @wraps(view)
    def wrapper(*args, **kwargs):
        try:
            data = view(*args, **kwargs)
        except interview.InterviewError as exc:
            payload = {"ok": False, "error": exc.message, "code": exc.code or "ERROR"}
            payload.update(exc.extra)
            return jsonify(payload), exc.status
        return jsonify(data)

    return wrapper


def _user_id() -> int:
    user = security.resolve_current_user()
    return int(user["id"]) if user else 0


def _json_body() -> dict:
    body = request.get_json(silent=True)
    return body if isinstance(body, dict) else {}


def _valid_slug(raw) -> str:
    slug = str(raw or "").strip()
    return slug if catalog.get_interview_direction(slug) else ""


# ---------------------------------------------------------------------------
# 登录回跳路径（401 时由 security.api_login_required 生成 login_url）
# ---------------------------------------------------------------------------

def _reveal_fallback(qid: int) -> str:
    """未登录展开答案：回到「该题所在方向的刷题页 + ?q=<qid>」，登录后自动展开。"""
    try:
        item = interview.get_question(int(qid))
        slug = item.get("slug") or ""
    except Exception:  # noqa: BLE001 - 回跳构造失败不能影响 401
        slug = ""
    if slug:
        return f"/interview/{slug}/practice?q={int(qid)}"
    return "/interview"


def _progress_fallback() -> str:
    slug = _valid_slug(request.args.get("slug"))
    return f"/interview/{slug}/practice" if slug else "/interview"


# ---------------------------------------------------------------------------
# 公开接口
# ---------------------------------------------------------------------------

@bp.route("/directions", methods=["GET"])
@action
def directions():
    return {"items": interview.directions_payload(_user_id())}


@bp.route("/questions", methods=["GET"])
@action
def questions():
    slug = str(request.args.get("slug") or "").strip()
    if not slug:
        raise interview.InterviewError("缺少方向参数", 400, "VALIDATION")
    filter_ = (request.args.get("filter") or "all").strip().lower()
    if filter_ not in interview.FILTERS:
        filter_ = "all"
    return interview.list_questions(
        slug,
        user_id=_user_id(),
        page=request.args.get("page") or 1,
        page_size=request.args.get("page_size") or 20,
        filter_=filter_,
    )


@bp.route("/questions/<int:qid>", methods=["GET"])
@action
def question_detail(qid: int):
    return interview.get_question(int(qid), _user_id())


# ---------------------------------------------------------------------------
# 登录接口
# ---------------------------------------------------------------------------

@bp.route("/questions/<int:qid>/reveal", methods=["POST"])
@security.api_login_required(message="登录后可查看参考答案", fallback_path=_reveal_fallback)
@action
def reveal(qid: int):
    user = security.resolve_current_user() or {}
    limited, retry_after = captcha.hit_action_rate(
        f"user:{user.get('id', 0)}", "interview_reveal",
        REVEAL_RATE_LIMIT, REVEAL_RATE_WINDOW,
    )
    if limited:
        raise interview.InterviewError(
            "查看答案过于频繁，请稍后再试", 429, "RATE_LIMITED",
            {"retry_after": retry_after},
        )
    return interview.reveal_answer(int(qid))


@bp.route("/ratings", methods=["POST"])
@security.api_login_required(message="请先登录后再自评", fallback_path="/interview")
@action
def rate():
    body = _json_body()
    try:
        question_id = int(body.get("question_id") or 0)
    except (TypeError, ValueError):
        question_id = 0
    if not question_id:
        raise interview.InterviewError("缺少题目 ID", 400, "VALIDATION")
    return interview.rate_question(_user_id(), question_id, body.get("rating"))


@bp.route("/progress", methods=["GET"])
@security.api_login_required(message="登录后查看学习进度", fallback_path=_progress_fallback)
@action
def progress():
    slug = str(request.args.get("slug") or "").strip()
    if not slug:
        raise interview.InterviewError("缺少方向参数", 400, "VALIDATION")
    return interview.progress(slug, _user_id())
