"""Favorite model and queries."""

import uuid
from dataclasses import dataclass, field

from db.connection import get_db


@dataclass
class Favorite:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = ""
    project_id: str = ""
    created_at: str = ""


async def add_favorite(user_id: str, project_id: str) -> bool:
    db = await get_db()
    try:
        fav_id = str(uuid.uuid4())
        await db.execute(
            "INSERT OR IGNORE INTO favorites (id, user_id, project_id) VALUES (?, ?, ?)",
            (fav_id, user_id, project_id),
        )
        await db.execute(
            "UPDATE projects SET favorite_count = (SELECT COUNT(*) FROM favorites WHERE project_id = ?) WHERE id = ?",
            (project_id, project_id),
        )
        await db.commit()
        return True
    except Exception:
        return False
    finally:
        await db.close()


async def remove_favorite(user_id: str, project_id: str) -> bool:
    db = await get_db()
    try:
        await db.execute(
            "DELETE FROM favorites WHERE user_id = ? AND project_id = ?",
            (user_id, project_id),
        )
        await db.execute(
            "UPDATE projects SET favorite_count = (SELECT COUNT(*) FROM favorites WHERE project_id = ?) WHERE id = ?",
            (project_id, project_id),
        )
        await db.commit()
        return True
    except Exception:
        return False
    finally:
        await db.close()


async def is_favorited(user_id: str, project_id: str) -> bool:
    db = await get_db()
    try:
        async with db.execute(
            "SELECT 1 FROM favorites WHERE user_id = ? AND project_id = ?",
            (user_id, project_id),
        ) as cur:
            row = await cur.fetchone()
            return row is not None
    finally:
        await db.close()


async def list_favorites(user_id: str, page: int = 1, page_size: int = 12) -> tuple[list[dict], int]:
    db = await get_db()
    try:
        async with db.execute(
            "SELECT COUNT(*) FROM favorites WHERE user_id = ?",
            (user_id,),
        ) as cur:
            row = await cur.fetchone()
            total = row[0] if row else 0

        async with db.execute(
            """SELECT p.id, p.name, p.tagline, p.industry, p.region, p.stage, p.amount,
                      p.favorite_count, p.comment_count, p.created_at, f.created_at as fav_date
               FROM favorites f JOIN projects p ON f.project_id = p.id
               WHERE f.user_id = ? ORDER BY f.created_at DESC LIMIT ? OFFSET ?""",
            (user_id, page_size, (page - 1) * page_size),
        ) as cur:
            rows = await cur.fetchall()

        return [dict(row) for row in rows], total
    finally:
        await db.close()
