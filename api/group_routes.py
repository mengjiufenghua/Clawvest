import aiosqlite
from db.connection import get_db
"""Group chat API routes."""
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, Field
from auth.middleware import get_current_user
from models.user import User
from models.chat_group import (
    add_group_members, create_group, delete_group, get_group, get_member_role,
    list_user_groups, remove_group_member, update_group, update_member_role,
)
from models.friendship import are_friends
from models.group_message import get_group_messages

router = APIRouter(prefix="/api/groups", tags=["groups"])


class CreateBody(BaseModel):
    name: str
    description: str = ""
    group_type: str = "collaborative"  # "collaborative" | "agent_room"
    agent_ids: list[str] = Field(default_factory=list)  # for agent_room: selected personal agents


class UpdateBody(BaseModel):
    name: str = Field(default="")
    description: str = Field(default="")
    openclaw_enabled: int = Field(default=-1)


class MembersBody(BaseModel):
    user_ids: list[str]


class RoleBody(BaseModel):
    role: str


def _check_owner(g, uid):
    if g["owner_id"] != uid:
        raise HTTPException(403, detail="只有群主可以执行此操作")


def _check_admin(g, uid):
    role = next((m["role"] for m in g.get("members", []) if m["user_id"] == uid), "")
    if role not in ("owner", "admin"):
        raise HTTPException(403, detail="需要群主或管理员权限")


@router.post("")
async def create(body: CreateBody, user: User = Depends(get_current_user)):
    g = await create_group(user.id, body.name, body.description, body.group_type)
    if g is None:
        raise HTTPException(500, detail="创建失败")
    # For agent_room: add selected personal agents as BOTH members and group agents
    if body.group_type == "agent_room" and body.agent_ids:
        from models.group_agent import create_agent as _ca
        from models.personal_agent import get_personal_agent
        for paid in body.agent_ids:
            pa = await get_personal_agent(paid)
            if pa and pa["owner_id"] == user.id:
                await _ca(g["id"], pa["name"], user.id, pa.get("persona",""), "public")
                # Also add as member
                db = await get_db()
                try:
                    await db.execute(
                        "INSERT INTO group_members (id,group_id,user_id,role,member_type,agent_ref_id,joined_at) VALUES (?,?,?,?,?,?,datetime('now'))",
                        (str(__import__('uuid').uuid4()), g["id"], pa["id"], "member", "personal_agent", pa["id"]))
                    await db.commit()
                finally:
                    await db.close()
    return {"group": g, "group_type": body.group_type}


@router.get("")
async def list_groups(user: User = Depends(get_current_user)):
    return {"items": await list_user_groups(user.id)}


@router.get("/{group_id}")
async def view_group(group_id: str, user: User = Depends(get_current_user)):
    g = await get_group(group_id)
    if g is None:
        raise HTTPException(404, detail="群组不存在")
    role = next((m["role"] for m in g["members"] if m["user_id"] == user.id), "")
    if not role:
        raise HTTPException(403, detail="你不是该群成员")
    return {"group": g, "my_role": role}


@router.put("/{group_id}")
async def edit_group(group_id: str, body: UpdateBody, user: User = Depends(get_current_user)):
    g = await get_group(group_id)
    if g is None:
        raise HTTPException(404, detail="群组不存在")
    _check_owner(g, user.id)
    fields = {}
    if body.name: fields["name"] = body.name
    if body.description: fields["description"] = body.description
    if body.openclaw_enabled >= 0: fields["openclaw_enabled"] = body.openclaw_enabled
    if fields:
        await update_group(group_id, **fields)
    return {"ok": True}


@router.delete("/{group_id}")
async def remove_group(group_id: str, user: User = Depends(get_current_user)):
    g = await get_group(group_id)
    if g is None:
        raise HTTPException(404, detail="群组不存在")
    _check_owner(g, user.id)
    await delete_group(group_id)
    return {"ok": True}


@router.post("/{group_id}/members")
async def invite_members(group_id: str, body: MembersBody, user: User = Depends(get_current_user)):
    g = await get_group(group_id)
    if g is None:
        raise HTTPException(404, detail="群组不存在")
    _check_admin(g, user.id)
    for uid in body.user_ids:
        # For agent rooms, skip friend check (agents are being added)
        if g.get("group_type") != "agent_room":
            if not await are_friends(user.id, uid):
                raise HTTPException(400, detail=f"用户 {uid} 不是你的好友，只能邀请好友入群")
    await add_group_members(group_id, body.user_ids)
    return {"ok": True}


@router.delete("/{group_id}/members/{member_id}")
async def kick_member(group_id: str, member_id: str, user: User = Depends(get_current_user)):
    g = await get_group(group_id)
    if g is None:
        raise HTTPException(404, detail="群组不存在")
    _check_admin(g, user.id)
    await remove_group_member(group_id, member_id)
    return {"ok": True}


@router.put("/{group_id}/members/{member_id}/role")
async def set_role(group_id: str, member_id: str, body: RoleBody, user: User = Depends(get_current_user)):
    g = await get_group(group_id)
    if g is None:
        raise HTTPException(404, detail="群组不存在")
    _check_owner(g, user.id)
    if body.role not in ("admin", "member"):
        raise HTTPException(400, detail="角色只能是 admin 或 member")
    await update_member_role(group_id, member_id, body.role)
    return {"ok": True}


@router.post("/{group_id}/leave")
async def leave_group(group_id: str, user: User = Depends(get_current_user)):
    g = await get_group(group_id)
    if g is None:
        raise HTTPException(404, detail="群组不存在")
    if g["owner_id"] == user.id:
        raise HTTPException(400, detail="群主不能退出，请先转让群主或删除群组")
    await remove_group_member(group_id, user.id)
    return {"ok": True}


@router.get("/{group_id}/messages")
async def group_history(group_id: str, user: User = Depends(get_current_user),
                         before_id: str = "", limit: int = 50):
    g = await get_group(group_id)
    if g is None:
        raise HTTPException(404, detail="群组不存在")
    role = await get_member_role(group_id, user.id)
    if not role:
        raise HTTPException(403, detail="你不是该群成员")
    msgs = await get_group_messages(group_id, before_id, limit)
    return {"messages": msgs}

# ===== Per-member folder access settings =====

class GroupFolderSettingsBody(BaseModel):
    allowed_folder_ids: list[str] = Field(default_factory=list)
    allowed_folders: dict[str, str] = Field(default_factory=dict)


@router.get("/{group_id}/folder-settings")
async def get_group_folder_settings(group_id: str, user: User = Depends(get_current_user)):
    db = await get_db()
    try:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT folder_settings FROM group_members WHERE group_id = ? AND user_id = ?",
            (group_id, user.id))
        row = await cur.fetchone()
        if not row:
            raise HTTPException(404, detail="你不是该群成员")
        import json
        settings = json.loads(row["folder_settings"]) if row["folder_settings"] else {}
        return {"allowed_folders": settings.get("allowed_folders", {}),
                "allowed_folder_ids": settings.get("allowed_folder_ids", [])}
    finally:
        await db.close()


@router.put("/{group_id}/folder-settings")
async def update_group_folder_settings(group_id: str, body: GroupFolderSettingsBody, user: User = Depends(get_current_user)):
    db = await get_db()
    try:
        import json
        cur = await db.execute(
            "SELECT folder_settings FROM group_members WHERE group_id = ? AND user_id = ?",
            (group_id, user.id))
        row = await cur.fetchone()
        old = json.loads(row["folder_settings"]) if row and row["folder_settings"] else {}
        if body.allowed_folders is not None:
            old["allowed_folders"] = body.allowed_folders
        if body.allowed_folder_ids is not None:
            old["allowed_folder_ids"] = body.allowed_folder_ids
        settings = json.dumps(old)
        await db.execute(
            "UPDATE group_members SET folder_settings = ? WHERE group_id = ? AND user_id = ?",
            (settings, group_id, user.id))
        await db.commit()
        return {"ok": True}
    finally:
        await db.close()

# ===== Multi-Agent management =====

class CreateAgentBody(BaseModel):
    name: str
    system_prompt: str = ""
    visibility: str = "public"  # "public" | "private"
    provider_type: str = "openclaw"  # 群 Agent 只能用 openclaw

class UpdateAgentBody(BaseModel):
    name: str | None = None
    system_prompt: str | None = None
    can_kick: int | None = None
    can_invite: int | None = None
    llm_id: str | None = None
    can_search: int | None = None
    can_analyze: int | None = None
    can_manage_space: int | None = None


@router.get("/{group_id}/agents")
async def list_agents(group_id: str, user: User = Depends(get_current_user)):
    from models.group_agent import list_group_agents
    return {"items": await list_group_agents(group_id)}


@router.post("/{group_id}/agents")
async def create_agent(group_id: str, body: CreateAgentBody, user: User = Depends(get_current_user)):
    from models.group_agent import create_agent, list_group_agents
    g = await get_group(group_id)
    if g is None: raise HTTPException(404, detail="群组不存在")
    if body.provider_type not in ("openclaw", "hermes"):
        raise HTTPException(400, detail="群 Agent 只能使用云端引擎（OpenClaw / Hermes），不能接入本地或自定义 Agent")
    # Check for duplicate agent name
    existing = await list_group_agents(group_id)
    if any(a["name"] == body.name for a in existing):
        raise HTTPException(400, detail=f"Agent '{body.name}' 已存在，请勿重复添加")
    result = await create_agent(group_id, body.name, user.id, body.system_prompt, body.visibility, provider_type=body.provider_type)
    if result is None: raise HTTPException(500, detail="创建失败")
    # For non-owner members, default all permissions to 0
    if g["owner_id"] != user.id:
        from models.group_agent import update_agent as _ua2
        await _ua2(result["id"], can_kick=0, can_invite=0)
    return {"agent": result}


@router.put("/{group_id}/agents/{agent_id}")
async def update_agent(group_id: str, agent_id: str, body: UpdateAgentBody, user: User = Depends(get_current_user)):
    from models.group_agent import update_agent as ua
    g = await get_group(group_id)
    if g is None: raise HTTPException(404, detail="群组不存在")
    if g["owner_id"] != user.id: raise HTTPException(403, detail="只有群主可以修改Agent")
    fields = {k: v for k, v in body.dict().items() if v is not None}
    if fields:
        await ua(agent_id, **fields)
    return {"ok": True}


@router.delete("/{group_id}/agents/{agent_id}")
async def remove_agent(group_id: str, agent_id: str, user: User = Depends(get_current_user)):
    from models.group_agent import delete_agent as da
    g = await get_group(group_id)
    if g is None: raise HTTPException(404, detail="群组不存在")
    # Group owner or agent creator can delete
    from models.group_agent import get_agent as _ga2
    agent = await _ga2(agent_id)
    if g["owner_id"] != user.id and (not agent or agent.get("created_by") != user.id):
        raise HTTPException(403, detail="只有群主或 Agent 创建者可以删除")
    await da(agent_id)
    return {"ok": True}

# ===== Group agent skill configuration =====

@router.get("/{group_id}/agents/{agent_id}/skills")
async def get_group_agent_skills(group_id: str, agent_id: str, user: User = Depends(get_current_user)):
    from models.group_agent import get_agent_memory
    raw = await get_agent_memory(agent_id, "public", "enabled_skills")
    import json
    return {"enabled_skills": json.loads(raw) if raw else []}


@router.put("/{group_id}/agents/{agent_id}/skills")
async def set_group_agent_skills(group_id: str, agent_id: str, body: dict, user: User = Depends(get_current_user)):
    from models.group_agent import set_agent_memory
    import json
    skills = body.get("enabled_skills", [])
    await set_agent_memory(agent_id, "enabled_skills", json.dumps(skills), partition="public")
    return {"ok": True}

# Group agent avatar upload
@router.post("/{group_id}/agents/{agent_id}/avatar")
async def upload_agent_avatar(group_id: str, agent_id: str, file: UploadFile = File(...), user: User = Depends(get_current_user)):
    from models.group_agent import update_agent as _ua3
    content = await file.read()
    if len(content) > 2 * 1024 * 1024:
        raise HTTPException(400, detail="头像不能超过2MB")
    from adapters.file_storage.local import get_file_storage
    storage = get_file_storage()
    avatar_path = await storage.save(content, f"agent_avatar_{agent_id}.png")
    full_path = storage.get_path(avatar_path)
    await _ua3(agent_id, avatar=full_path)
    return {"avatar_url": full_path}

# Invite personal agent as member
class InviteAgentBody(BaseModel):
    agent_id: str
    agent_name: str = "Agent"

@router.post("/{group_id}/invite-agent")
async def invite_agent(group_id: str, body: InviteAgentBody, user: User = Depends(get_current_user)):
    from models.personal_agent import get_personal_agent
    pa = await get_personal_agent(body.agent_id)
    if pa is None or pa["owner_id"] != user.id:
        raise HTTPException(403, detail="只能邀请自己的Agent")
    db = await get_db()
    try:
        mid = str(__import__("uuid").uuid4())
        now = str(__import__("datetime").datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ"))
        await db.execute(
            "INSERT INTO group_members (id,group_id,user_id,role,member_type,agent_ref_id,joined_at) VALUES (?,?,?,?,?,?,?)",
            (mid, group_id, body.agent_id, "member", "personal_agent", body.agent_id, now))
        await db.commit()
        # Also create as group_agent so it can be @mentioned
        from models.group_agent import create_agent as _ca2, list_group_agents
        existing = await list_group_agents(group_id)
        if not any(a["name"] == pa["name"] for a in existing):
            await _ca2(group_id, pa["name"], user.id, pa.get("persona",""), "private", pa["id"])
        return {"ok": True, "agent_name": pa["name"]}
    finally:
        await db.close()
