"""Group message model and queries."""
import uuid, json
from db.connection import get_db


async def add_group_message(group_id: str, sender_id: str | None, content: str,
                            content_type: str = "text", mentions: list | None = None) -> dict:
    db = await get_db()
    try:
        mid = str(uuid.uuid4())
        now = str(__import__("datetime").datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ"))
        mjson = json.dumps(mentions or [], ensure_ascii=False)
        await db.execute(
            "INSERT INTO group_messages (id,group_id,sender_id,content,content_type,mentioned_users,created_at) VALUES (?,?,?,?,?,?,?)",
            (mid, group_id, sender_id, content, content_type, mjson, now))
        await db.commit()
        sender_info = {"id": sender_id}
        if sender_id:
            cur = await db.execute("SELECT username, nickname, avatar_url FROM users WHERE id=?", (sender_id,))
            row = await cur.fetchone()
            if row:
                sender_info = {"id": sender_id, "username": row[0], "nickname": row[1], "avatar_url": row[2]}
        return {"id": mid, "group_id": group_id, "sender": sender_info,
                "content": content, "content_type": content_type,
                "mentions": mentions or [], "created_at": now}
    finally:
        await db.close()


async def get_group_messages(group_id: str, before_id: str = "", limit: int = 50) -> list[dict]:
    db = await get_db()
    try:
        db.row_factory = __import__("aiosqlite").Row
        if before_id:
            cur = await db.execute(
                """SELECT gm.*, u.username, u.nickname, u.avatar_url
                   FROM group_messages gm LEFT JOIN users u ON gm.sender_id = u.id
                   WHERE gm.group_id=? AND gm.id < ? ORDER BY gm.created_at DESC LIMIT ?""",
                (group_id, before_id, limit))
        else:
            cur = await db.execute(
                """SELECT gm.*, u.username, u.nickname, u.avatar_url
                   FROM group_messages gm LEFT JOIN users u ON gm.sender_id = u.id
                   WHERE gm.group_id=? ORDER BY gm.created_at DESC LIMIT ?""",
                (group_id, limit))
        msgs = []
        for r in await cur.fetchall():
            d = dict(r)
            # Nest sender info to match add_group_message format
            d["sender"] = {"id": d.pop("sender_id", None), "username": d.pop("username", None),
                           "nickname": d.pop("nickname", None), "avatar_url": d.pop("avatar_url", None)}
            msgs.append(d)
        return list(reversed(msgs))
    finally:
        await db.close()


async def delete_group_message(msg_id: str) -> bool:
    db = await get_db()
    try:
        await db.execute("DELETE FROM group_messages WHERE id=?", (msg_id,))
        await db.commit()
        return True
    except Exception:
        return False
    finally:
        await db.close()


async def get_recent_messages(group_id: str, limit: int = 20) -> list[dict]:
    db = await get_db()
    try:
        db.row_factory = __import__("aiosqlite").Row
        cur = await db.execute(
            """SELECT gm.*, u.username, u.nickname
               FROM group_messages gm LEFT JOIN users u ON gm.sender_id = u.id
               WHERE gm.group_id=? ORDER BY gm.created_at DESC LIMIT ?""",
            (group_id, limit))
        rows = []
        for r in await cur.fetchall():
            d = dict(r)
            d["sender"] = {"id": d.pop("sender_id", None), "username": d.pop("username", None),
                           "nickname": d.pop("nickname", None)}
            rows.append(d)
        return list(reversed(rows))
    finally:
        await db.close()
