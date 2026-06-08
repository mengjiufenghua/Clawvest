"""Personal agent model and queries."""
import uuid, json
from db.connection import get_db


async def create_personal_agent(owner_id: str, name: str, persona: str = "", avatar: str = "🦞",
                                provider_type: str = "openclaw", provider_config: str = "{}",
                                llm_base_url: str = "", llm_api_key: str = "", llm_model: str = "") -> dict | None:
    db = await get_db()
    try:
        # Generate ID: {owner_id}-agent-{seq} (use MAX seq, not COUNT, to avoid gaps)
        cur = await db.execute("SELECT id FROM personal_agents WHERE owner_id=?", (owner_id,))
        prefix = f"{owner_id}-agent-"
        max_seq = 0
        for (eid,) in await cur.fetchall():
            if eid.startswith(prefix):
                try:
                    max_seq = max(max_seq, int(eid[len(prefix):]))
                except ValueError:
                    pass
        seq = max_seq + 1
        aid = f"{owner_id}-agent-{seq}"
        now = str(__import__("datetime").datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ"))
        await db.execute(
            "INSERT INTO personal_agents (id,owner_id,name,avatar,persona,provider_type,provider_config,llm_base_url,llm_api_key,llm_model,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (aid, owner_id, name, avatar, persona, provider_type, provider_config, llm_base_url, llm_api_key, llm_model, now))
        await db.commit()
        return {"id": aid, "owner_id": owner_id, "name": name, "avatar": avatar,
                "persona": persona, "lifecycle": "active", "provider_type": provider_type,
                "provider_config": provider_config, "llm_base_url": llm_base_url,
                "llm_api_key": llm_api_key, "llm_model": llm_model, "created_at": now}
    except Exception as e:
        import sys, traceback
        print(f"[CREATE AGENT ERROR] {e}", file=sys.stderr)
        traceback.print_exc()
        return None
    finally:
        await db.close()


async def list_personal_agents(owner_id: str) -> list[dict]:
    db = await get_db()
    try:
        db.row_factory = __import__("aiosqlite").Row
        cur = await db.execute(
            "SELECT * FROM personal_agents WHERE owner_id=? ORDER BY created_at DESC", (owner_id,))
        return [dict(r) for r in await cur.fetchall()]
    finally:
        await db.close()


async def get_personal_agent(agent_id: str) -> dict | None:
    db = await get_db()
    try:
        db.row_factory = __import__("aiosqlite").Row
        cur = await db.execute("SELECT * FROM personal_agents WHERE id=?", (agent_id,))
        row = await cur.fetchone()
        if not row:
            return None
        agent = dict(row)
        # Get accessible folders
        fcur = await db.execute(
            "SELECT sf.id, sf.name FROM space_folders sf JOIN personal_agent_folders paf ON sf.id=paf.folder_id WHERE paf.agent_id=?",
            (agent_id,))
        agent["folders"] = [dict(r) for r in await fcur.fetchall()]
        return agent
    finally:
        await db.close()


async def update_personal_agent(agent_id: str, **fields) -> bool:
    db = await get_db()
    try:
        for k, v in fields.items():
            if k in ("name", "avatar", "persona", "model", "lifecycle", "provider_type", "provider_config", "llm_id", "llm_base_url", "llm_api_key", "llm_model"):
                await db.execute(f"UPDATE personal_agents SET {k}=? WHERE id=?", (v, agent_id))
        await db.commit()
        return True
    except Exception:
        return False
    finally:
        await db.close()


async def delete_personal_agent(agent_id: str) -> bool:
    db = await get_db()
    try:
        await db.execute("DELETE FROM agent_memories WHERE agent_id=?", (agent_id,))
        await db.execute("DELETE FROM personal_agent_folders WHERE agent_id=?", (agent_id,))
        # Clean up chat sessions for this agent
        cur = await db.execute("SELECT id FROM chat_sessions WHERE context_json LIKE ?", (f'%"agent_id":"{agent_id}"%',))
        for row in await cur.fetchall():
            await db.execute("DELETE FROM chat_messages WHERE session_id=?", (row[0],))
            await db.execute("DELETE FROM chat_sessions WHERE id=?", (row[0],))
        await db.execute("DELETE FROM personal_agents WHERE id=?", (agent_id,))
        await db.commit()
        return True
    except Exception:
        return False
    finally:
        await db.close()


async def set_agent_folders(agent_id: str, folder_ids: list[str]) -> bool:
    db = await get_db()
    try:
        await db.execute("DELETE FROM personal_agent_folders WHERE agent_id=?", (agent_id,))
        for fid in folder_ids:
            await db.execute(
                "INSERT OR IGNORE INTO personal_agent_folders (agent_id, folder_id) VALUES (?,?)",
                (agent_id, fid))
        await db.commit()
        return True
    except Exception:
        return False
    finally:
        await db.close()
