"""Chat group model and queries."""
import uuid
from db.connection import get_db


async def create_group(owner_id: str, name: str, desc: str = "", group_type: str = "collaborative") -> dict | None:
    db = await get_db()
    try:
        gid = str(uuid.uuid4())
        now = str(__import__("datetime").datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ"))
        await db.execute(
            "INSERT INTO chat_groups (id,name,description,owner_id,group_type,created_at) VALUES (?,?,?,?,?,?)",
            (gid, name, desc, owner_id, group_type, now))
        await db.execute(
            "INSERT INTO group_members (id,group_id,user_id,role,joined_at) VALUES (?,?,?,?,?)",
            (str(uuid.uuid4()), gid, owner_id, "owner", now))
        await db.commit()
        return {"id": gid, "name": name, "description": desc, "owner_id": owner_id,
                "openclaw_enabled": 0, "created_at": now}
    except Exception as e:
        import sys, traceback
        print(f"[CREATE GROUP ERROR] {e}", file=sys.stderr)
        traceback.print_exc()
        try: await db.rollback()
        except: pass
        return None
    finally:
        await db.close()


async def list_user_groups(user_id: str) -> list[dict]:
    db = await get_db()
    try:
        db.row_factory = __import__("aiosqlite").Row
        cur = await db.execute(
            """SELECT g.*, gm.role FROM chat_groups g
               JOIN group_members gm ON g.id = gm.group_id
               WHERE gm.user_id = ? ORDER BY g.created_at DESC""", (user_id,))
        return [dict(r) for r in await cur.fetchall()]
    finally:
        await db.close()


async def get_group(group_id: str) -> dict | None:
    db = await get_db()
    try:
        db.row_factory = __import__("aiosqlite").Row
        cur = await db.execute("SELECT * FROM chat_groups WHERE id = ?", (group_id,))
        row = await cur.fetchone()
        if not row:
            return None
        g = dict(row)
        cur = await db.execute(
            """SELECT gm.*,
               COALESCE(u.username, pa.name) as username,
               COALESCE(u.nickname, pa.name) as nickname,
               COALESCE(u.avatar_url, '') as avatar_url,
               CASE WHEN gm.member_type='personal_agent' THEN pa.name ELSE COALESCE(u.nickname, u.username) END as display_name,
               gm.member_type
               FROM group_members gm
               LEFT JOIN users u ON gm.user_id = u.id
               LEFT JOIN personal_agents pa ON gm.agent_ref_id = pa.id
               WHERE gm.group_id = ?""", (group_id,))
        g["members"] = [dict(r) for r in await cur.fetchall()]
        return g
    finally:
        await db.close()


async def update_group(group_id: str, **fields) -> bool:
    db = await get_db()
    try:
        for k, v in fields.items():
            if k in ("name", "description", "openclaw_enabled"):
                await db.execute(f"UPDATE chat_groups SET {k} = ? WHERE id = ?", (v, group_id))
        await db.commit()
        return True
    except Exception:
        return False
    finally:
        await db.close()


async def add_group_members(group_id: str, user_ids: list[str]) -> bool:
    db = await get_db()
    try:
        now = str(__import__("datetime").datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ"))
        for uid in user_ids:
            await db.execute(
                "INSERT OR IGNORE INTO group_members (id,group_id,user_id,role,joined_at) VALUES (?,?,?,?,?)",
                (str(uuid.uuid4()), group_id, uid, "member", now))
        await db.commit()
        return True
    except Exception:
        return False
    finally:
        await db.close()


async def remove_group_member(group_id: str, user_id: str) -> bool:
    db = await get_db()
    try:
        await db.execute(
            "DELETE FROM group_members WHERE group_id=? AND user_id=? AND role != 'owner'",
            (group_id, user_id))
        await db.commit()
        return True
    except Exception:
        return False
    finally:
        await db.close()


async def update_member_role(group_id: str, user_id: str, role: str) -> bool:
    db = await get_db()
    try:
        await db.execute(
            "UPDATE group_members SET role=? WHERE group_id=? AND user_id=? AND role != 'owner'",
            (role, group_id, user_id))
        await db.commit()
        return True
    except Exception:
        return False
    finally:
        await db.close()


async def get_member_role(group_id: str, user_id: str) -> str:
    db = await get_db()
    try:
        cur = await db.execute(
            "SELECT role FROM group_members WHERE group_id=? AND user_id=?",
            (group_id, user_id))
        row = await cur.fetchone()
        return row[0] if row else ""
    finally:
        await db.close()


async def delete_group(group_id: str) -> bool:
    db = await get_db()
    try:
        # Cascade delete: messages, members, agents, then group
        await db.execute("DELETE FROM agent_memories WHERE agent_id IN (SELECT id FROM group_agents WHERE group_id=?)", (group_id,))
        await db.execute("DELETE FROM agent_permissions WHERE agent_id IN (SELECT id FROM group_agents WHERE group_id=?)", (group_id,))
        await db.execute("DELETE FROM group_agents WHERE group_id=?", (group_id,))
        await db.execute("DELETE FROM group_messages WHERE group_id=?", (group_id,))
        await db.execute("DELETE FROM group_members WHERE group_id=?", (group_id,))
        await db.execute("DELETE FROM chat_groups WHERE id=?", (group_id,))
        await db.commit()
        return True
    except Exception:
        return False
    finally:
        await db.close()


async def group_count_for_user(user_id: str) -> int:
    db = await get_db()
    try:
        cur = await db.execute(
            "SELECT COUNT(*) FROM group_members WHERE user_id=?", (user_id,))
        row = await cur.fetchone()
        return row[0] if row else 0
    finally:
        await db.close()
