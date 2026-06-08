"""Friendship model and queries."""
import uuid
from db.connection import get_db

async def list_friends(user_id: str) -> list[dict]:
    db = await get_db()
    try:
        db.row_factory = __import__("aiosqlite").Row
        cur = await db.execute("""SELECT f.*, u.username, u.nickname, u.avatar_url, u.bio, u.title
            FROM friendships f JOIN users u ON f.friend_id = u.id WHERE f.user_id = ? ORDER BY u.nickname""", (user_id,))
        return [dict(r) for r in await cur.fetchall()]
    finally:
        await db.close()

async def remove_friendship(user_id: str, friend_id: str) -> bool:
    db = await get_db()
    try:
        await db.execute("DELETE FROM friendships WHERE (user_id=? AND friend_id=?) OR (user_id=? AND friend_id=?)", (user_id, friend_id, friend_id, user_id))
        await db.commit()
        return True
    except Exception:
        return False
    finally:
        await db.close()

async def are_friends(u1: str, u2: str) -> bool:
    db = await get_db()
    try:
        cur = await db.execute("SELECT COUNT(*) FROM friendships WHERE user_id=? AND friend_id=?", (u1, u2))
        row = await cur.fetchone()
        return row[0] > 0 if row else False
    finally:
        await db.close()

async def friend_count(user_id: str) -> int:
    db = await get_db()
    try:
        cur = await db.execute("SELECT COUNT(*) FROM friendships WHERE user_id=?", (user_id,))
        row = await cur.fetchone()
        return row[0] if row else 0
    finally:
        await db.close()
