"""Skill registry API routes."""
import uuid, json, re
from pathlib import Path
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from pydantic import BaseModel
from auth.middleware import get_current_user
from models.user import User
from models.skill_registry import (
    get_catalog, get_categories, get_installed_skills,
    install_skill, uninstall_skill, toggle_skill, CATALOG, SKILLS_DIR,
)

router = APIRouter(prefix="/api/skills", tags=["skills"])


@router.get("/catalog")
async def catalog(category: str = Query(default=""), scope: str = Query(default=""), user: User = Depends(get_current_user)):
    items = await get_catalog(category)
    installed = await get_installed_skills(user.id)
    installed_ids = {s["skill_id"] for s in installed}
    for item in items:
        item["installed"] = item["id"] in installed_ids
        inst = next((s for s in installed if s["skill_id"] == item["id"]), None)
        if inst:
            item["enabled"] = bool(inst.get("enabled", 1))
            item["installed_at"] = inst.get("installed_at", "")
        item["scope"] = item.get("scope", "all")  # ensure scope is in response
    if scope:
        # Filter: "personal" → show "all" + "personal"; "group" → show "all" + "group"
        items = [i for i in items if i.get("scope", "all") in ("all", scope)]
    return {"items": items, "total": len(items)}


@router.get("/categories")
async def categories():
    return {"items": await get_categories()}


@router.get("/installed")
async def installed(user: User = Depends(get_current_user)):
    return {"items": await get_installed_skills(user.id)}


@router.post("/install/{skill_id}")
async def install(skill_id: str, user: User = Depends(get_current_user)):
    result = await install_skill(skill_id, user.id)
    if result is None:
        raise HTTPException(404, detail="Skill不存在")
    return {"skill": result}


@router.delete("/uninstall/{skill_id}")
async def uninstall(skill_id: str, user: User = Depends(get_current_user)):
    ok = await uninstall_skill(skill_id, user.id)
    if not ok:
        raise HTTPException(500, detail="卸载失败")
    return {"ok": True}


@router.put("/toggle/{skill_id}")
async def toggle(skill_id: str, body: dict, user: User = Depends(get_current_user)):
    enabled = body.get("enabled", True)
    await toggle_skill(skill_id, enabled)
    return {"ok": True}


@router.get("/info/{skill_id}")
async def skill_info(skill_id: str, user: User = Depends(get_current_user)):
    skill = next((s for s in CATALOG if s["id"] == skill_id), None)
    if skill is None:
        raise HTTPException(404, detail="Skill不存在")
    installed_list = await get_installed_skills(user.id)
    inst = next((s for s in installed_list if s["skill_id"] == skill_id), None)
    skill["installed"] = inst is not None
    if inst:
        skill["enabled"] = bool(inst.get("enabled", 1))
        skill["installed_at"] = inst.get("installed_at", "")
    return {"skill": skill}


# ===== Custom skill upload =====

@router.post("/upload")
async def upload_skill(
    file: UploadFile = File(...),
    name: str = Query(default=""),
    description: str = Query(default=""),
    category: str = Query(default="custom"),
    scope: str = Query(default="personal"),
    user: User = Depends(get_current_user),
):
    """Upload a custom Python skill handler."""
    if not file.filename or not file.filename.endswith(".py"):
        raise HTTPException(400, detail="只支持上传 .py 文件")

    content = (await file.read()).decode("utf-8")
    if len(content) > 100 * 1024:
        raise HTTPException(400, detail="文件不能超过 100KB")

    # Validate handler function exists
    if "async def handler" not in content and "def handler" not in content:
        raise HTTPException(400, detail="文件中必须包含 async def handler(**kwargs) 函数")

    skill_id = f"custom_{user.id}_{uuid.uuid4().hex[:8]}"
    skill_name = name or file.filename.replace(".py", "")
    if scope not in ("personal", "group", "all"):
        scope = "personal"

    # Create skill directory and files
    skill_dir = SKILLS_DIR / skill_id
    skill_dir.mkdir(parents=True, exist_ok=True)
    (skill_dir / "scripts").mkdir(exist_ok=True)

    # Write handler
    handler_path = skill_dir / "scripts" / f"{skill_id}_handler.py"
    handler_path.write_text(content, encoding="utf-8")

    # Extract function name (async def handler or def handler)
    func_name = "handler"

    # Write SKILL.md with tool definitions
    # Try to extract tool metadata from a __tool__ comment or use defaults
    tool_name_match = re.search(r'__tool_name__\s*=\s*["\']([^"\']+)["\']', content)
    tool_desc_match = re.search(r'__tool_desc__\s*=\s*["\']([^"\']+)["\']', content)
    tool_name = tool_name_match.group(1) if tool_name_match else f"custom_{skill_id}"
    tool_desc = tool_desc_match.group(1) if tool_desc_match else (description or f"自定义Skill: {skill_name}")

    # Try to extract parameter info from function signature
    params_str = '{"type":"object","properties":{},"required":[]}'
    param_match = re.search(r'async def handler\(([^)]*)\)', content)
    if not param_match:
        param_match = re.search(r'def handler\(([^)]*)\)', content)
    if param_match:
        params_text = param_match.group(1)
        props = {}
        required = []
        for p in params_text.split(","):
            p = p.strip()
            if not p or p in ("self", "**kwargs", "*"):
                continue
            pname = p.split(":")[0].split("=")[0].strip()
            if pname:
                props[pname] = {"type": "string", "description": f"Parameter: {pname}"}
                if "=" not in p:  # no default = required
                    required.append(pname)
        params_str = json.dumps({"type": "object", "properties": props, "required": required}, ensure_ascii=False)

    skmd = f"""---
name: "{skill_name}"
description: "{tool_desc}"
category: "{category}"
author: "{user.username}"
version: "1.0.0"
scope: "{scope}"

tool_custom_name: "{tool_name}"
tool_custom_description: "{tool_desc}"
tool_custom_entrypoint: "scripts/{skill_id}_handler.py:{func_name}"
tool_custom_parameters: |
  {params_str}
---

# {skill_name}

{tool_desc}

## 上传者

{user.username} ({user.nickname or user.username})
"""
    (skill_dir / "SKILL.md").write_text(skmd, encoding="utf-8")

    # Add to user's installed skills
    from db.connection import get_db
    db = await get_db()
    try:
        now = str(__import__("datetime").datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ"))
        sid = str(uuid.uuid4())
        await db.execute(
            "INSERT OR IGNORE INTO installed_skills (id, skill_id, user_id, name, description, category, author, version, icon, scope, installed_at, enabled) VALUES (?,?,?,?,?,?,?,?,?,?,?,1)",
            (sid, skill_id, user.id, skill_name, tool_desc, category, user.username, "1.0.0", "🛠️", scope, now))
        await db.commit()
    finally:
        await db.close()

    # Reload gateway to pick up new skill
    from openclaw.gateway import _gateway
    global _gateway
    import openclaw.gateway as gw_mod
    gw_mod._gateway = None

    return {
        "skill": {
            "id": skill_id,
            "name": skill_name,
            "description": tool_desc,
            "category": category,
            "scope": scope,
            "tool_name": tool_name,
        }
    }
