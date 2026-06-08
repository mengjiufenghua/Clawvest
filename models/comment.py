"""Comment model and queries."""

import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from db.connection import get_db


@dataclass
class Comment:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = ""
    project_id: str = ""
    rating: int = 0
    content: str = ""
    edit_history_json: str | None = None
    created_at: str = ""
    updated_at: str = ""


async def create_comment(user_id: str, project_id: str, content: str, rating: int = 0) -> Comment | None:
    db = await get_db()
    try:
        # Anti-duplicate: check within 5 seconds
        now = datetime.now(timezone.utc)
        five_sec_ago = (now.replace(second=now.second - 5) if now.second >= 5
                        else now.replace(minute=now.minute - 1, second=now.second + 55))
        now_str = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        ago_str = five_sec_ago.strftime("%Y-%m-%dT%H:%M:%SZ")

        async with db.execute(
            "SELECT id FROM comments WHERE user_id = ? AND project_id = ? AND content = ? AND created_at > ?",
            (user_id, project_id, content, ago_str),
        ) as cur:
            if await cur.fetchone():
                return None  # Duplicate

        comment_id = str(uuid.uuid4())
        await db.execute(
            """INSERT INTO comments (id, user_id, project_id, rating, content, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (comment_id, user_id, project_id, rating, content, now_str, now_str),
        )
        await db.execute(
            "UPDATE projects SET comment_count = (SELECT COUNT(*) FROM comments WHERE project_id = ?) WHERE id = ?",
            (project_id, project_id),
        )
        await db.commit()
        return Comment(id=comment_id, user_id=user_id, project_id=project_id,
                       rating=rating, content=content, created_at=now_str, updated_at=now_str)
    except Exception:
        await db.rollback()
        return None
    finally:
        await db.close()


async def list_comments(project_id: str, page: int = 1, page_size: int = 20) -> tuple[list[dict], int]:
    db = await get_db()
    try:
        async with db.execute(
            "SELECT COUNT(*) FROM comments WHERE project_id = ?",
            (project_id,),
        ) as cur:
            row = await cur.fetchone()
            total = row[0] if row else 0

        async with db.execute(
            """SELECT c.*, u.nickname, u.avatar_url
               FROM comments c JOIN users u ON c.user_id = u.id
               WHERE c.project_id = ?
               ORDER BY c.created_at DESC LIMIT ? OFFSET ?""",
            (project_id, page_size, (page - 1) * page_size),
        ) as cur:
            rows = await cur.fetchall()

        return [dict(row) for row in rows], total
    finally:
        await db.close()
