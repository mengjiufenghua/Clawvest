"""Group AI Agent model and queries."""
import uuid, json
from db.connection import get_db


async def create_agent(group_id: str, name: str, created_by: str, system_prompt: str = "", visibility: str = "public", personal_agent_id: str = "", provider_type: str = "openclaw") -> dict | None:
    db = await get_db()
    try:
        # Generate ID: {group_id}-agent-{seq}
        cur = await db.execute("SELECT id FROM group_agents WHERE group_id=?", (group_id,))
        prefix = f"{group_id}-agent-"
        max_seq = 0
        for (eid,) in await cur.fetchall():
            if eid.startswith(prefix):
                try:
                    max_seq = max(max_seq, int(eid[len(prefix):]))
                except ValueError:
                    pass
        aid = f"{group_id}-agent-{max_seq + 1}"
        now = str(__import__("datetime").datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ"))
        await db.execute(
            "INSERT INTO group_agents (id,group_id,name,system_prompt,created_by,visibility,personal_agent_id,provider_type,created_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (aid, group_id, name, system_prompt, created_by, visibility, personal_agent_id or None, provider_type, now))
        await db.execute(
            "INSERT INTO agent_permissions (agent_id) VALUES (?)", (aid,))
        await db.commit()
        return {"id": aid, "group_id": group_id, "name": name, "system_prompt": system_prompt,
                "created_by": created_by, "visibility": visibility, "provider_type": provider_type, "created_at": now}
    except Exception:
        return None
    finally:
        await db.close()


async def list_group_agents(group_id: str) -> list[dict]:
    db = await get_db()
    try:
        db.row_factory = __import__("aiosqlite").Row
        cur = await db.execute(
            "SELECT ga.*, ap.can_kick, ap.can_invite, ap.can_search, ap.can_analyze, ap.can_manage_space, u.nickname as created_by_name FROM group_agents ga LEFT JOIN users u ON ga.created_by = u.id LEFT JOIN agent_permissions ap ON ga.id = ap.agent_id WHERE ga.group_id = ? ORDER BY ga.created_at",
            (group_id,))
        return [dict(r) for r in await cur.fetchall()]
    finally:
        await db.close()


async def get_agent(agent_id: str) -> dict | None:
    db = await get_db()
    try:
        db.row_factory = __import__("aiosqlite").Row
        cur = await db.execute(
            "SELECT ga.*, ap.can_kick, ap.can_invite, ap.can_search, ap.can_analyze, ap.can_manage_space, u.nickname as created_by_name FROM group_agents ga LEFT JOIN users u ON ga.created_by = u.id LEFT JOIN agent_permissions ap ON ga.id = ap.agent_id WHERE ga.id = ?",
            (agent_id,))
        row = await cur.fetchone()
        return dict(row) if row else None
    finally:
        await db.close()


async def find_agent_by_name(group_id: str, name: str) -> dict | None:
    db = await get_db()
    try:
        db.row_factory = __import__("aiosqlite").Row
        cur = await db.execute(
            "SELECT ga.*, ap.can_kick, ap.can_invite, ap.can_search, ap.can_analyze, ap.can_manage_space, u.nickname as created_by_name FROM group_agents ga LEFT JOIN users u ON ga.created_by = u.id LEFT JOIN agent_permissions ap ON ga.id = ap.agent_id WHERE ga.group_id = ? AND ga.name = ?",
            (group_id, name))
        row = await cur.fetchone()
        return dict(row) if row else None
    finally:
        await db.close()


async def update_agent(agent_id: str, **fields) -> bool:
    db = await get_db()
    try:
        for k, v in fields.items():
            if k in ("name", "system_prompt", "model", "avatar", "llm_id"):
                await db.execute(f"UPDATE group_agents SET {k}=? WHERE id=?", (v, agent_id))
            elif k in ("can_kick", "can_invite", "can_search", "can_analyze", "can_manage_space"):
                await db.execute(f"UPDATE agent_permissions SET {k}=? WHERE agent_id=?", (v, agent_id))
        await db.commit()
        return True
    except Exception:
        return False
    finally:
        await db.close()


async def delete_agent(agent_id: str) -> bool:
    db = await get_db()
    try:
        await db.execute("DELETE FROM agent_memories WHERE agent_id=?", (agent_id,))
        await db.execute("DELETE FROM agent_permissions WHERE agent_id=?", (agent_id,))
        await db.execute("DELETE FROM group_agents WHERE id=?", (agent_id,))
        await db.commit()
        return True
    except Exception:
        return False
    finally:
        await db.close()


async def get_agent_memory(agent_id: str, partition: str = "public", key: str = "context") -> str:
    db = await get_db()
    try:
        cur = await db.execute(
            "SELECT mem_value FROM agent_memories WHERE agent_id=? AND partition_type=? AND mem_key=?",
            (agent_id, partition, key))
        row = await cur.fetchone()
        return row[0] if row else ""
    finally:
        await db.close()


async def set_agent_memory(agent_id: str, key: str, value: str,
                           partition: str = "public", source_folder_id: str | None = None) -> bool:
    db = await get_db()
    try:
        mid = str(uuid.uuid4())
        await db.execute(
            "INSERT OR REPLACE INTO agent_memories (id, agent_id, partition_type, source_folder_id, mem_key, mem_value, created_at) VALUES (?,?,?,?,?,?,datetime('now'))",
            (mid, agent_id, partition, source_folder_id, key, value))
        await db.commit()
        return True
    except Exception:
        return False
    finally:
        await db.close()


async def get_agent_all_memory(agent_id: str) -> dict:
    """Get all memory partitions for an agent."""
    db = await get_db()
    try:
        db.row_factory = __import__("aiosqlite").Row
        cur = await db.execute(
            "SELECT partition_type, mem_key, mem_value, source_folder_id FROM agent_memories WHERE agent_id=? ORDER BY created_at DESC",
            (agent_id,))
        result = {"public": {}, "authorized": {}}
        for r in await cur.fetchall():
            d = dict(r)
            result[d["partition_type"]][d["mem_key"]] = d["mem_value"]
        return result
    finally:
        await db.close()


async def get_agent_lifecycle(agent_id: str) -> str:
    db = await get_db()
    try:
        cur = await db.execute("SELECT lifecycle FROM group_agents WHERE id=?", (agent_id,))
        row = await cur.fetchone()
        return row[0] if row else "active"
    finally:
        await db.close()


async def set_agent_lifecycle(agent_id: str, state: str) -> bool:
    db = await get_db()
    try:
        await db.execute("UPDATE group_agents SET lifecycle=? WHERE id=?", (state, agent_id))
        await db.commit()
        return True
    except Exception:
        return False
    finally:
        await db.close()


async def clear_agent_partition(agent_id: str, partition: str) -> bool:
    db = await get_db()
    try:
        await db.execute("DELETE FROM agent_memories WHERE agent_id=? AND partition_type=?", (agent_id, partition))
        await db.commit()
        return True
    except Exception:
        return False
    finally:
        await db.close()
