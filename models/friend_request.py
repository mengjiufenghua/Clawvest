"""Friend request model and queries."""
import uuid
from dataclasses import dataclass, field
from db.connection import get_db

@dataclass
class FriendRequest:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    from_user_id: str = ""
    to_user_id: str = ""
    message: str = ""
    status: str = "pending"
    created_at: str = ""

async def create_request(from_id: str, to_id: str, msg: str = "") -> dict | None:
    db = await get_db()
    try:
        rid = str(uuid.uuid4())
        now = str(__import__("datetime").datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ"))
        await db.execute("INSERT INTO friend_requests (id,from_user_id,to_user_id,message,status,created_at) VALUES (?,?,?,?,?,?)",
                         (rid, from_id, to_id, msg, "pending", now))
        await db.commit()
        return {"id": rid, "status": "pending"}
    except Exception:
        await db.rollback()
        return None
    finally:
        await db.close()

async def list_requests(user_id: str) -> list[dict]:
    db = await get_db()
    try:
        db.row_factory = __import__("aiosqlite").Row
        cur = await db.execute(
            """SELECT fr.*, u.nickname as user_nickname, u.username as user_username
               FROM friend_requests fr JOIN users u ON fr.from_user_id = u.id
               WHERE fr.to_user_id = ? AND fr.status = 'pending'""", (user_id,))
        received = []
        async for r in cur: received.append({**dict(r), "direction": "received"})
        cur = await db.execute(
            """SELECT fr.*, u.nickname as user_nickname, u.username as user_username
               FROM friend_requests fr JOIN users u ON fr.to_user_id = u.id
               WHERE fr.from_user_id = ? AND fr.status = 'pending'""", (user_id,))
        sent = []
        async for r in cur: sent.append({**dict(r), "direction": "sent"})
        return {"received": received, "sent": sent}
    finally:
        await db.close()

async def accept_request(req_id: str) -> bool:
    db = await get_db()
    try:
        cur = await db.execute("SELECT from_user_id, to_user_id FROM friend_requests WHERE id=? AND status='pending'", (req_id,))
        row = await cur.fetchone()
        if not row: return False
        f_id, t_id = row[0], row[1]
        now = str(__import__("datetime").datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ"))
        await db.execute("UPDATE friend_requests SET status='accepted' WHERE id=?", (req_id,))
        for u, fr in [(f_id, t_id), (t_id, f_id)]:
            await db.execute("INSERT OR IGNORE INTO friendships (id,user_id,friend_id,created_at) VALUES (?,?,?,?)",
                             (str(uuid.uuid4()), u, fr, now))
        await db.commit()
        return True
    except Exception:
        await db.rollback()
        return False
    finally:
        await db.close()

async def reject_request(req_id: str) -> bool:
    db = await get_db()
    try:
        await db.execute("UPDATE friend_requests SET status='rejected' WHERE id=?", (req_id,))
        await db.commit()
        return True
    except Exception:
        await db.rollback()
        return False
    finally:
        await db.close()

async def is_pending(from_id: str, to_id: str) -> bool:
    db = await get_db()
    try:
        cur = await db.execute("SELECT COUNT(*) FROM friend_requests WHERE from_user_id=? AND to_user_id=? AND status='pending'", (from_id, to_id))
        row = await cur.fetchone()
        return row[0] > 0 if row else False
    finally:
        await db.close()
