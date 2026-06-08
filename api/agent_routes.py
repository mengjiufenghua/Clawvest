from fastapi import File, UploadFile
"""Personal agent API routes."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from auth.middleware import get_current_user
from models.user import User
from models.personal_agent import (
    create_personal_agent, list_personal_agents, get_personal_agent,
    update_personal_agent, delete_personal_agent, set_agent_folders,
)

router = APIRouter(prefix="/api/agents/personal", tags=["personal-agents"])


class CreateAgentBody(BaseModel):
    name: str
    persona: str = ""
    avatar: str = "🤖"
    provider_type: str = "openclaw"
    provider_config: str = "{}"
    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = ""


class UpdateAgentBody(BaseModel):
    name: str | None = None
    persona: str | None = None
    avatar: str | None = None
    lifecycle: str | None = None
    folder_ids: list[str] | None = None
    provider_type: str | None = None
    provider_config: str | None = None
    llm_id: str | None = None
    llm_base_url: str | None = None
    llm_api_key: str | None = None
    llm_model: str | None = None


@router.get("")
async def list_agents(user: User = Depends(get_current_user)):
    return {"items": await list_personal_agents(user.id)}


@router.post("")
async def create_agent(body: CreateAgentBody, user: User = Depends(get_current_user)):
    result = await create_personal_agent(user.id, body.name, body.persona, body.avatar,
                                          body.provider_type, body.provider_config,
                                          body.llm_base_url, body.llm_api_key, body.llm_model)
    if result is None:
        raise HTTPException(500, detail="创建失败")
    return {"agent": result}


# ===== LLM API Registry =====

@router.get("/llm-registry")
async def llm_registry():
    """Return official LLM APIs (no keys)."""
    from models.llm_registry import get_registry
    items = get_registry()
    return {"items": [{k: v for k, v in r.items() if k != "api_key"} for r in items]}


@router.get("/{agent_id}")
async def view_agent(agent_id: str, user: User = Depends(get_current_user)):
    agent = await get_personal_agent(agent_id)
    if agent is None or agent["owner_id"] != user.id:
        raise HTTPException(404, detail="Agent不存在")
    return {"agent": agent}


@router.put("/{agent_id}")
async def edit_agent(agent_id: str, body: UpdateAgentBody, user: User = Depends(get_current_user)):
    agent = await get_personal_agent(agent_id)
    if agent is None or agent["owner_id"] != user.id:
        raise HTTPException(404, detail="Agent不存在")
    fields = {k: v for k, v in body.dict().items() if v is not None and k != "folder_ids"}
    if fields:
        await update_personal_agent(agent_id, **fields)
    if body.folder_ids is not None:
        await set_agent_folders(agent_id, body.folder_ids)
    return {"ok": True}


@router.delete("/{agent_id}")
async def remove_agent(agent_id: str, user: User = Depends(get_current_user)):
    agent = await get_personal_agent(agent_id)
    if agent is None or agent["owner_id"] != user.id:
        raise HTTPException(404, detail="Agent不存在")
    await delete_personal_agent(agent_id)
    return {"ok": True}

# Avatar upload for personal agents
@router.post("/{agent_id}/avatar")
async def upload_avatar(agent_id: str, file: UploadFile = File(...), user: User = Depends(get_current_user)):
    agent = await get_personal_agent(agent_id)
    if agent is None or agent["owner_id"] != user.id:
        raise HTTPException(404, detail="Agent不存在")
    content = await file.read()
    if len(content) > 2 * 1024 * 1024:
        raise HTTPException(400, detail="头像不能超过2MB")
    from adapters.file_storage.local import get_file_storage
    storage = get_file_storage()
    avatar_path = await storage.save(content, f"agent_avatar_{agent_id}.png")
    full_path = storage.get_path(avatar_path)
    await update_personal_agent(agent_id, avatar=full_path)
    return {"avatar_url": full_path}

# Per-agent skill configuration
@router.get("/{agent_id}/skills")
async def get_agent_skills(agent_id: str, user: User = Depends(get_current_user)):
    agent = await get_personal_agent(agent_id)
    if agent is None or agent["owner_id"] != user.id:
        raise HTTPException(404, detail="Agent不存在")
    from models.group_agent import get_agent_memory
    raw = await get_agent_memory(agent_id, "public", "enabled_skills")
    import json
    return {"enabled_skills": json.loads(raw) if raw else []}


class SkillsBody(BaseModel):
    enabled_skills: list[str] = Field(default_factory=list)


@router.put("/{agent_id}/skills")
async def set_agent_skills(agent_id: str, body: SkillsBody, user: User = Depends(get_current_user)):
    agent = await get_personal_agent(agent_id)
    if agent is None or agent["owner_id"] != user.id:
        raise HTTPException(404, detail="Agent不存在")
    from models.group_agent import set_agent_memory
    import json
    await set_agent_memory(agent_id, "enabled_skills", json.dumps(body.enabled_skills), partition="public")
    return {"ok": True}
