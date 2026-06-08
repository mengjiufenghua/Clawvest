"""Chat REST API routes."""
import json

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from auth.middleware import get_current_user
from models.chat_session import create_session, get_user_active_session, update_session_context
from models.user import User
from services.chat_service import get_chat_history, process_chat_message

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatSendRequest(BaseModel):
    message: str
    session_id: str = Field(default="")
    channel: str = Field(default="web")
    engine: str = Field(default="auto")
    agent_id: str = Field(default="")
    has_attachment: bool = Field(default=False)
    attachment_info: dict | None = Field(default=None)


@router.post("/send")
async def send_message(req: ChatSendRequest, user: User = Depends(get_current_user)):
    response = await process_chat_message(
        user_id=user.id, message=req.message, channel=req.channel,
        session_id=req.session_id, engine=req.engine, agent_id=req.agent_id,
        has_attachment=req.has_attachment, attachment_info=req.attachment_info,
    )
    return response


@router.get("/history/{session_id}")
async def history(session_id: str, user: User = Depends(get_current_user)):
    messages = await get_chat_history(session_id)
    return {"messages": messages}


@router.get("/session")
async def current_session(agent_id: str = Query(default=""), user: User = Depends(get_current_user)):
    session = await get_user_active_session(user.id, "web")
    if session and agent_id:
        ctx = json.loads(session.context_json) if session.context_json else {}
        if ctx.get("agent_id") != agent_id:
            session = None
    if session is None:
        return {"session": None, "messages": []}
    messages = await get_chat_history(session.id)
    return {"session": session.to_dict(), "messages": messages}


# ===== Folder access settings =====

class ChatSettingsBody(BaseModel):
    allowed_folder_ids: list[str] = Field(default_factory=list)
    allowed_folders: dict[str, str] = Field(default_factory=dict)


@router.get("/settings")
async def get_chat_settings(user: User = Depends(get_current_user)):
    session = await get_user_active_session(user.id, "web")
    ctx = json.loads(session.context_json) if (session and session.context_json) else {}
    return {"allowed_folders": ctx.get("allowed_folders", {}), "allowed_folder_ids": ctx.get("allowed_folder_ids", [])}


@router.put("/settings")
async def update_chat_settings(body: ChatSettingsBody, user: User = Depends(get_current_user)):
    session = await get_user_active_session(user.id, "web")
    if not session:
        session = await create_session(user.id, "web")
    ctx = json.loads(session.context_json) if session.context_json else {}
    if body.allowed_folders is not None:
        ctx["allowed_folders"] = body.allowed_folders
    if body.allowed_folder_ids is not None:
        ctx["allowed_folder_ids"] = body.allowed_folder_ids
    await update_session_context(session.id, ctx)
    return {"ok": True}
