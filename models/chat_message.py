"""Chat message model and queries."""

import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from db.connection import get_db


@dataclass
class ChatMessage:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str = ""
    role: str = "user"
    content: str = ""
    content_type: str = "text"
    metadata_json: str = "{}"
    created_at: str = ""

    def to_dict(self) -> dict:
        try:
            metadata = json.loads(self.metadata_json)
        except json.JSONDecodeError:
            metadata = {}
        return {
            "id": self.id,
            "session_id": self.session_id,
            "role": self.role,
            "content": self.content,
            "content_type": self.content_type,
            "metadata": metadata,
            "created_at": self.created_at,
        }


async def add_message(
    session_id: str,
    role: str,
    content: str,
    content_type: str = "text",
    metadata: dict | None = None,
) -> ChatMessage:
    db = await get_db()
    try:
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        msg_id = str(uuid.uuid4())
        metadata_json = json.dumps(metadata or {}, ensure_ascii=False)
        await db.execute(
            """INSERT INTO chat_messages (id, session_id, role, content, content_type, metadata_json, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (msg_id, session_id, role, content, content_type, metadata_json, now),
        )
        await db.commit()
        await db.execute(
            "UPDATE chat_sessions SET updated_at = ? WHERE id = ?",
            (now, session_id),
        )
        await db.commit()
        return ChatMessage(
            id=msg_id, session_id=session_id, role=role,
            content=content, content_type=content_type,
            metadata_json=metadata_json, created_at=now,
        )
    finally:
        await db.close()


async def get_messages(session_id: str, limit: int = 50) -> list[dict]:
    db = await get_db()
    try:
        async with db.execute(
            "SELECT * FROM chat_messages WHERE session_id = ? ORDER BY created_at ASC LIMIT ?",
            (session_id, limit),
        ) as cur:
            rows = await cur.fetchall()
        return [ChatMessage(**dict(row)).to_dict() for row in rows]
    finally:
        await db.close()
