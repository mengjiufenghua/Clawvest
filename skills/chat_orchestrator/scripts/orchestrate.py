"""Main chat orchestrator: session management, intent dispatch, response routing."""

import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from models.chat_message import add_message, get_messages
from models.chat_session import (
    ChatSession,
    create_session,
    get_session,
    get_user_active_session,
    update_session_role,
)
from models.user import get_user_by_id, update_user_role
from skills.chat_orchestrator.scripts._founder_chat import handle_founder_message
from skills.chat_orchestrator.scripts._intent_router import classify_intent
from skills.chat_orchestrator.scripts._investor_chat import handle_investor_message
from skills.shared.scripts._llm import get_llm_client


WELCOME_MESSAGE = "你好！我是🦞小投虾助手。请问您是投资人还是项目方？"
ROLE_RESPONSES = {
    "investor": (
        "好的！您现在是投资人身份。您可以：\n"
        "🔍 自然语言搜索项目（如「找深圳硬科技天使轮项目」）\n"
        "❤️ 收藏感兴趣的项目\n"
        "📊 查看项目详情"
    ),
    "founder": (
        "好的！您现在是项目方身份。您可以：\n"
        "📤 上传BP文件开始提交项目\n"
        "📝 回复「提交项目」对话式填写资料\n"
        "📋 查看审核状态"
    ),
}


async def handler(ctx: Any = None, **params) -> dict:
    user_id = params.get("user_id", "")
    message = params.get("message", "").strip()
    channel = params.get("channel", "web")
    session_id = params.get("session_id", "")
    has_attachment = params.get("has_attachment", False)
    attachment_info = params.get("attachment_info")

    # Load or create session
    session = None
    if session_id:
        session = await get_session(session_id)

    if session is None:
        session = await get_user_active_session(user_id, channel)
    if session is None:
        session = await create_session(user_id, channel)

    # Load user for role check
    user = await get_user_by_id(user_id)
    user_role = user.role if user else ""

    # Save user message
    await add_message(session.id, "user", message or "[attachment]", "text")

    # Role detection
    if not user_role and not session.user_role:
        role_detected = _detect_role_in_message(message)
        if role_detected:
            await update_user_role(user_id, role_detected)
            await update_session_role(session.id, role_detected)
            user_role = role_detected
            session.user_role = role_detected
            response = {
                "response_type": "text",
                "text": ROLE_RESPONSES.get(role_detected, ""),
                "role_detected": role_detected,
            }
        else:
            response = {
                "response_type": "text",
                "text": WELCOME_MESSAGE,
            }
    elif not user_role:
        response = {
            "response_type": "text",
            "text": WELCOME_MESSAGE,
        }
    else:
        # Already has role, process normally
        intent = classify_intent(message, has_attachment, user_role)

        if intent == "greeting":
            role_text = ROLE_RESPONSES.get(user_role, "")
            response = {
                "response_type": "text",
                "text": f"你好！{role_text}",
            }
        elif intent == "investor_search":
            response = await handle_investor_message(session, message, channel)
        elif intent in ("founder_submit", "check_status"):
            response = await handle_founder_message(
                session, message, user_id, has_attachment, attachment_info, channel,
            )
        else:
            response = await _handle_general(message, user_role)


async def _handle_general(message: str, user_role: str) -> dict:
    role_text = "投资人" if user_role == "investor" else "项目方"
    try:
        from openclaw.gateway import get_gateway as _ggw3
        _gw3 = _ggw3()
        prompt = f"""你是一个创投平台的投资顾问AI助手，名叫"小投虾"。用户是{role_text}身份。
请用友好、简洁的中文回复用户的问题。
用户问题：{message}"""
        _gwres = await _gw3.chat(user_message=prompt, user_role=user_role or "investor")
        _txt = _gwres.get("text", "") or ""
        if not _txt or len(_txt) < 5:
            raise Exception("Empty response")
        return {"response_type": "text", "text": _txt.strip(), "via": "openclaw"}
    except Exception:
        return {
            "response_type": "text",
            "text": "不确定您的意思，您可以试试说：\n🔍 找项目 / 搜深圳硬科技\n📤 上传BP / 提交项目\n📋 查看审核状态",
        }

    # Save assistant message
    assistant_text = response.get("text", "")
    await add_message(
        session.id, "assistant", assistant_text,
        content_type=response.get("response_type", "text"),
        metadata=response,
    )

    response["session_id"] = session.id
    return response


def _detect_role_in_message(message: str) -> str:
    msg_lower = message.lower()
    investor_kw = ["投资人", "投资", "investor", "找项目", "看项目"]
    founder_kw = ["项目方", "创业者", "founder", "融资", "发布项目", "提交项目"]
    if any(kw in msg_lower for kw in investor_kw):
        return "investor"
    if any(kw in msg_lower for kw in founder_kw):
        return "founder"
    return ""
