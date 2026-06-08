"""Chat session model and queries."""

import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from db.connection import get_db


@dataclass
class ChatSession:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = ""
    channel: str = "web"
    feishu_chat_id: str | None = None
    user_role: str = ""
    context_json: str = "{}"
    status: str = "active"
    created_at: str = ""
    updated_at: str = ""

    def get_context(self) -> dict:
        try:
            return json.loads(self.context_json)
        except json.JSONDecodeError:
            return {}

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "channel": self.channel,
            "user_role": self.user_role,
            "context": self.get_context(),
            "status": self.status,
            "created_at": self.created_at,
        }


async def create_session(user_id: str, channel: str = "web", user_role: str = "") -> ChatSession:
    db = await get_db()
    try:
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        session_id = str(uuid.uuid4())
        await db.execute(
            """INSERT INTO chat_sessions (id, user_id, channel, user_role, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (session_id, user_id, channel, user_role, now, now),
        )
        await db.commit()
        return ChatSession(
            id=session_id, user_id=user_id, channel=channel,
            user_role=user_role, created_at=now, updated_at=now,
        )
    finally:
        await db.close()


async def get_session(session_id: str) -> ChatSession | None:
    db = await get_db()
    try:
        async with db.execute(
            "SELECT * FROM chat_sessions WHERE id = ? AND status = 'active'",
            (session_id,),
        ) as cur:
            row = await cur.fetchone()
            if row:
                return ChatSession(**dict(row))
    finally:
        await db.close()
    return None


async def update_session_context(session_id: str, context: dict) -> None:
    db = await get_db()
    try:
        await db.execute(
            "UPDATE chat_sessions SET context_json = ?, updated_at = datetime('now') WHERE id = ?",
            (json.dumps(context, ensure_ascii=False), session_id),
        )
        await db.commit()
    finally:
        await db.close()


async def update_session_role(session_id: str, role: str) -> None:
    db = await get_db()
    try:
        await db.execute(
            "UPDATE chat_sessions SET user_role = ?, updated_at = datetime('now') WHERE id = ?",
            (role, session_id),
        )
        await db.commit()
    finally:
        await db.close()


async def get_user_active_session(user_id: str, channel: str = "web") -> ChatSession | None:
    db = await get_db()
    try:
        async with db.execute(
            "SELECT * FROM chat_sessions WHERE user_id = ? AND channel = ? AND status = 'active' ORDER BY created_at DESC LIMIT 1",
            (user_id, channel),
        ) as cur:
            row = await cur.fetchone()
            if row:
                return ChatSession(**dict(row))
    finally:
        await db.close()
    return None
