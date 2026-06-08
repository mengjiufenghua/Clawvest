"""Notification model and queries."""

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from db.connection import get_db


@dataclass
class Notification:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = ""
    type: str = "system"
    title: str = ""
    content: str = ""
    link_url: str | None = None
    is_read: int = 0
    created_at: str = ""


async def create_notification(
    user_id: str,
    type: str,
    title: str,
    content: str = "",
    link_url: str | None = None,
) -> Notification | None:
    db = await get_db()
    try:
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        notif_id = str(uuid.uuid4())
        await db.execute(
            """INSERT INTO notifications (id, user_id, type, title, content, link_url, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (notif_id, user_id, type, title, content, link_url, now),
        )
        await db.commit()
        return Notification(
            id=notif_id, user_id=user_id, type=type,
            title=title, content=content, link_url=link_url, created_at=now,
        )
    except Exception:
        return None
    finally:
        await db.close()


async def list_notifications(
    user_id: str,
    unread_only: bool = False,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[dict], int]:
    db = await get_db()
    try:
        where = "user_id = ?"
        if unread_only:
            where += " AND is_read = 0"

        async with db.execute(
            f"SELECT COUNT(*) FROM notifications WHERE {where}",
            (user_id,),
        ) as cur:
            row = await cur.fetchone()
            total = row[0] if row else 0

        async with db.execute(
            f"SELECT * FROM notifications WHERE {where} ORDER BY created_at DESC LIMIT ? OFFSET ?",
            (user_id, page_size, (page - 1) * page_size),
        ) as cur:
            rows = await cur.fetchall()

        return [dict(row) for row in rows], total
    finally:
        await db.close()


async def mark_read(notification_id: str) -> None:
    db = await get_db()
    try:
        await db.execute(
            "UPDATE notifications SET is_read = 1 WHERE id = ?",
            (notification_id,),
        )
        await db.commit()
    finally:
        await db.close()


async def mark_all_read(user_id: str) -> None:
    db = await get_db()
    try:
        await db.execute(
            "UPDATE notifications SET is_read = 1 WHERE user_id = ? AND is_read = 0",
            (user_id,),
        )
        await db.commit()
    finally:
        await db.close()


async def count_unread(user_id: str) -> int:
    db = await get_db()
    try:
        async with db.execute(
            "SELECT COUNT(*) FROM notifications WHERE user_id = ? AND is_read = 0",
            (user_id,),
        ) as cur:
            row = await cur.fetchone()
            return row[0] if row else 0
    finally:
        await db.close()
