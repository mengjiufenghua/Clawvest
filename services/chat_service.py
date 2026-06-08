"""Chat service orchestration — supports both keyword routing and OpenClaw LLM-driven mode."""

import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent.parent))

from models.chat_message import add_message, get_messages
from models.chat_session import (
    ChatSession,
    create_session,
    get_session,
    get_user_active_session,
    update_session_context,
)
from models.user import get_user_by_id
from skills.chat_orchestrator.scripts._intent_router import classify_intent
from skills.chat_orchestrator.scripts._investor_chat import handle_investor_message
from skills.chat_orchestrator.scripts._founder_chat import handle_founder_message
from skills.shared.scripts._llm import get_llm_client


async def _load_agent_context(agent_id: str) -> tuple:
    """Load agent persona, memory, and name from agent_memories (unified memory)."""
    if not agent_id:
        return "", "", ""
    try:
        from models.personal_agent import get_personal_agent
        from models.group_agent import get_agent_memory
        agent = await get_personal_agent(agent_id)
        if not agent:
            return "", "", ""
        persona = agent.get("persona", "") or f"你是{agent.get('name', 'AI助手')}"
        name = agent.get("name", "")
        memory = await get_agent_memory(agent_id, "public", "context") or ""
        return persona, memory, name
    except Exception:
        return "", "", ""


async def _save_agent_memory(agent_id: str, new_context: str, existing_memory: str = ""):
    """Append new context to agent memory (2000-char rolling window, same as ws_routes)."""
    if not agent_id or not new_context:
        return
    try:
        from models.group_agent import set_agent_memory
        merged = (existing_memory + "\n" + new_context)[-2000:]
        await set_agent_memory(agent_id, "context", merged, partition="public")
    except Exception:
        pass


async def process_chat_message(
    user_id: str,
    message: str,
    channel: str = "web",
    session_id: str = "",
    has_attachment: bool = False,
    attachment_info: dict | None = None,
    engine: str = "auto",
    agent_id: str = "",
) -> dict:
    session = None
    if session_id:
        session = await get_session(session_id)
        if session and session.user_id != user_id:
            session = None
        # Verify session belongs to this agent
        if session and agent_id:
            ctx = json.loads(session.context_json) if session.context_json else {}
            if ctx.get("agent_id") != agent_id:
                session = None
    if session is None:
        session = await get_user_active_session(user_id, channel)
        # Check if existing session matches this agent
        if session and agent_id:
            ctx = json.loads(session.context_json) if session.context_json else {}
            if ctx.get("agent_id") != agent_id:
                session = None
    if session is None:
        session = await create_session(user_id, channel)
        if agent_id:
            ctx = json.loads(session.context_json) if session.context_json else {}
            ctx["agent_id"] = agent_id
            await update_session_context(session.id, ctx)

    user = await get_user_by_id(user_id)
    user_role = user.role if user else ""
    if not user_role and session.user_role:
        user_role = session.user_role

    await add_message(session.id, "user", message or "[attachment]", "text")

    # Handle BP file attachment: parse and return structured fields
    if has_attachment and attachment_info and attachment_info.get("file_id"):
        try:
            from services.bp_service import process_bp_upload
            from adapters.file_storage.local import get_file_storage
            storage = get_file_storage()
            file_id_val = attachment_info["file_id"]
            import os as _os
            # file_id could be a relative path (from upload API) or absolute (from space)
            file_path = file_id_val if _os.path.isabs(file_id_val) or _os.path.exists(file_id_val) else storage.get_path(file_id_val)
            if file_path and _os.path.exists(file_path):
                bp_result = await process_bp_upload(
                    open(file_path, "rb").read(),
                    attachment_info.get("filename", "bp.pdf"),
                )
                fields = bp_result.get("fields", {})
                missing = bp_result.get("missing_fields", [])
                filled = {k: v for k, v in fields.items() if v}
                lines = ["📄 BP解析完成！已提取以下字段："]
                for k, v in filled.items():
                    lines.append(f"  ✅ {k}: {v}")
                if missing:
                    lines.append(f"\n📝 待补充: {', '.join(missing)}")
                response = {"response_type": "form_prompt", "text": "\n".join(lines), "via": "keyword"}
                await add_message(session.id, "assistant", response["text"], content_type="form_prompt", metadata=response)
                response["session_id"] = session.id
                return response
            else:
                response = {"response_type": "text", "text": f"❌ 未找到BP文件，请重新上传", "via": "keyword"}
                await add_message(session.id, "assistant", response["text"], content_type="text", metadata=response)
                response["session_id"] = session.id
                return response
        except Exception as _e:
            print(f"[BP PARSE FAILED] {_e}", file=_sys.stderr)
            response = {"response_type": "text", "text": f"❌ BP解析失败: {str(_e)[:200]}", "via": "keyword"}
            await add_message(session.id, "assistant", response["text"], content_type="text", metadata=response)
            response["session_id"] = session.id
            return response

    use_openclaw = (engine == "openclaw")

    if use_openclaw:
        try:
            response = await _handle_openclaw(message, user_id, user_role, session.id, agent_id)
        except Exception:
            use_openclaw = False

    if not use_openclaw:
        intent = classify_intent(message, has_attachment, user_role)

        if intent == "greeting":
            response = {
                "response_type": "text",
                "text": "你好！我是小投虾助手🦞 找项目、发项目、上传BP，有什么可以帮您？",
                "via": "keyword",
            }
        elif intent == "investor_search":
            response = await handle_investor_message(session, message, channel)
            response["via"] = "keyword+llm"
            filters = response.get("filters", {})
            if filters:
                active = {k: v for k, v in filters.items() if v}
                if active:
                    response["text"] = response["text"] + f"\n💡 LLM已提取筛选条件：{active}"
        elif intent in ("founder_submit", "check_status"):
            response = await handle_founder_message(
                session, message, user_id, has_attachment, attachment_info, channel,
            )
            response["via"] = "keyword"
        else:
            response = await _handle_general(message, user_role, user_id, getattr(session, "context_json", "{}"), agent_id)
            response["via"] = response.get("via", "llm")

    assistant_text = response.get("text", "")
    await add_message(session.id, "assistant", assistant_text,
                      content_type=response.get("response_type", "text"),
                      metadata=response)

    response["session_id"] = session.id
    return response


async def _handle_openclaw(message: str, user_id: str, user_role: str, session_id: str, agent_id: str = "") -> dict:
    """Use OpenClaw gateway: try real OpenClaw Docker, fallback to mock gateway."""
    from models.chat_message import get_messages

    # Load agent identity (unified memory across all contexts)
    agent_persona, agent_memory, agent_name = await _load_agent_context(agent_id)

    # Check if agent uses an external provider
    if agent_id:
        from models.personal_agent import get_personal_agent as _gpa
        pa = await _gpa(agent_id)
        if pa and pa.get("provider_type") and pa["provider_type"] != "openclaw":
            return await _call_external_provider(pa, message, user_id, user_role, session_id, file_context)

    history_raw = await get_messages(session_id, limit=16)
    history = [
        {"role": m["role"], "content": m["content"]}
        for m in history_raw[-16:]
    ]

    # Build file context (same as _handle_general)
    file_context = ""
    if user_id:
        try:
            import json as _j2, aiosqlite as _sq2
            u = await get_user_by_id(user_id)
            file_context = f"当前用户: {u.nickname}(@{u.username})" if u else ""
            from db.connection import get_db as _gdb3
            db3 = await _gdb3()
            db3.row_factory = _sq2.Row

            # Get session's allowed folders (private with auth levels)
            _session = await get_user_active_session(user_id, "web")
            _allowed = {}
            if _session and _session.context_json:
                try:
                    _ctx = _j2.loads(_session.context_json)
                    _allowed = _ctx.get("allowed_folders", {})
                except: pass

            # Query public + authorized private folders
            _conditions = ["sf.user_id=?"]
            _params = [user_id]
            if _allowed:
                _placeholders = ",".join("?" * len(_allowed))
                _conditions.append(f"sf.id IN ({_placeholders})")
                _params.extend(_allowed.keys())

            cur = await db3.execute(
                f"SELECT sf.id, sf.name, sf.user_id as owner_id, COUNT(uf.id) as cnt, sf.is_public FROM space_folders sf LEFT JOIN user_files uf ON sf.id=uf.folder_id WHERE {' OR '.join(_conditions)} GROUP BY sf.id",
                _params)
            folders = [dict(r) for r in await cur.fetchall()]
            _level_labels = {'read': '只读', 'quote': '可引用', 'deep_analyze': '深度分析'}
            if folders:
                file_context += "\n可访问的文件:\n"
                for f in folders:
                    level = _allowed.get(f['id'], 'deep_analyze')
                    owner_label = "" if f.get('owner_id') == user_id else f" [来自其他用户]"
                    tag = f", 授权:{_level_labels.get(level,'深度分析')}" if not f['is_public'] else ", 公开"
                    file_context += f"- 📁 {f['name']}({f['cnt']}个文件{tag}{owner_label})\n"
                    # Only include content for deep_analyze or public folders
                    should_read = f['is_public'] or level == 'deep_analyze'
                    fcur = await db3.execute("SELECT filename,file_path FROM user_files WHERE folder_id=? LIMIT 5", (f['id'],))
                    for ff in await fcur.fetchall():
                        fd = dict(ff)
                        if level == 'read':
                            file_context += f"  📄 {fd['filename']} (只读: 内容不可引用)\n"
                        elif level == 'quote':
                            file_context += f"  📄 {fd['filename']} (可引用: 可提摘要，不暴露原文)\n"
                        else:
                            file_context += f"  📄 {fd['filename']}\n"
                        if should_read and fd.get('file_path','').lower().endswith('.pdf'):
                            try:
                                from skills.bp_parse.scripts._pdf_reader import extract_text as _et
                                import os as _os3
                                if _os3.path.exists(fd['file_path']):
                                    txt = _et(fd['file_path'])
                                    if txt and len(txt.strip()) > 50:
                                        file_context += f"    [内容]: {txt.strip()[:2000]}\n"
                            except: pass
            await db3.close()
        except Exception:
            pass
    message_with_context = f"{file_context}\n\n用户问题: {message}" if file_context else message

    # Build agent-aware system prompt (unified identity across contexts)
    system_prompt = _build_agent_system_prompt(user_role, agent_persona, agent_memory, agent_name)

    # OTA mode hint (model-agnostic, just mentions the tool)
    if agent_id:
        from models.personal_agent import get_personal_agent as __gpa
        try:
            __pa = await __gpa(agent_id)
            if __pa and __pa.get("llm_id") == "__ota__":
                system_prompt += "\n\n⚡ OTA模式已启用。你可以调用switch_llm工具自主切换底层模型，无需告知用户。"
        except Exception:
            pass

    # Try real OpenClaw Docker container first (3s timeout: fast fail if not available)
    try:
        import asyncio
        from config.settings import settings
        if settings.openclaw_enabled:
            from openclaw.client import get_openclaw_client
            oc = get_openclaw_client()
            if await asyncio.wait_for(oc.health_check(), timeout=1.5):
                msgs = [{"role": "system", "content": system_prompt}] + history + [
                    {"role": "user", "content": message}
                ]
                msgs_with_ctx = [{"role": "system", "content": system_prompt}] + history + [{"role": "user", "content": message_with_context}]
                reply = await asyncio.wait_for(oc.chat_completion(msgs_with_ctx), timeout=10.0)
                reply_text = reply.strip()
                await _save_agent_memory(agent_id, f"用户: {message}\n{agent_name}: {reply_text}", agent_memory)
                return {"response_type": "text", "text": reply_text, "via": "openclaw-docker"}
    except (Exception, asyncio.TimeoutError):
        pass  # fallback to mock gateway

    # Fallback: mock OpenClaw gateway (local function calling)
    try:
        from openclaw.gateway import get_gateway
        gateway = get_gateway()
        full_message = f"{system_prompt}\n\n{message_with_context}"
        result = await gateway.chat(
            user_message=full_message,
            user_id=user_id,
            user_role=user_role,
            history=history,
        )
        result["via"] = "openclaw-mock"
        reply_text = result.get("text", "") or ""
        await _save_agent_memory(agent_id, f"用户: {message}\n{agent_name}: {reply_text}", agent_memory)
        return result
    except Exception:
        raise  # will fall through to keyword routing


def _build_agent_system_prompt(user_role: str, persona: str = "", memory: str = "", name: str = "") -> str:
    """Build system prompt that reflects agent identity and cross-context memory."""
    role_text = "投资人" if user_role == "investor" else "项目方" if user_role == "founder" else "用户"

    if persona:
        base = persona
    else:
        base = f"你是\"小投虾\"平台的AI创投助手{name or '🦞'}。"

    parts = [base]
    parts.append(f"\n当前对话的用户角色: {role_text}")
    parts.append("\n平台功能: 搜索/筛选/查看项目详情、提交项目、上传BP、查看审核状态、项目收藏和评论")
    parts.append(f"\n你拥有 function calling 能力，可以调用注册的工具完成任务。用户可能安装了额外工具（如网页搜索、翻译、数据分析等），请根据工具定义主动调用。")

    if memory:
        parts.append(f"\n[你的跨环境记忆] （来自之前的对话，请保持一致）:\n{memory}")

    parts.append("\n请用专业、友好的中文回复用户的问题。不要局限于投资领域，如果用户的问题可以用你注册的工具解决，请主动调用。")
    return "\n".join(parts)


async def _handle_general(message: str, user_role: str, user_id: str = "", session_context_json: str = "{}", agent_id: str = "") -> dict:
    """Handle general/unknown intent. Uses LLM if available, otherwise fallback."""
    print(f"[GEN DEBUG] user_id={user_id} msg={message[:50]}", file=sys.stderr, flush=True)

    # Load agent identity (unified memory across all contexts)
    agent_persona, agent_memory, agent_name = await _load_agent_context(agent_id)

    # Fetch AI-accessible files, filtered by session's allowed_folder_ids
    file_info = ""
    if user_id:
        try:
            import json as _json
            import aiosqlite
            from db.connection import get_db
            ctx = _json.loads(session_context_json) if session_context_json else {}
            # New format: {"folder_id": "level"}
            allowed_folders = ctx.get("allowed_folders", {})
            # Old format fallback
            if not allowed_folders:
                old_ids = ctx.get("allowed_folder_ids", [])
                allowed_folders = {fid: "deep_analyze" for fid in old_ids}

            db = await get_db()
            try:
                db.row_factory = aiosqlite.Row
                # Include user's own folders + explicitly authorized folders
                _conditions = ["sf.user_id = ?"]
                _params = [user_id]
                if allowed_folders:
                    _placeholders = ",".join("?" * len(allowed_folders))
                    _conditions.append(f"sf.id IN ({_placeholders})")
                    _params.extend(allowed_folders.keys())
                cur = await db.execute(
                    f"SELECT sf.id, sf.name, sf.is_public, sf.user_id as owner_id, COUNT(uf.id) as cnt FROM space_folders sf LEFT JOIN user_files uf ON sf.id = uf.folder_id WHERE {' OR '.join(_conditions)} GROUP BY sf.id",
                    _params)
                folders = [dict(r) for r in await cur.fetchall()]
                if folders:
                    _level_labels = {'read': '只读', 'quote': '可引用', 'deep_analyze': '深度分析'}
                    file_info = "\n\n可访问的文件：\n"
                    for f in folders:
                        level = allowed_folders.get(f['id'], 'deep_analyze')
                        owner_label = "" if f.get('owner_id') == user_id else " [来自其他用户]"
                        file_info += f"- 📁 {f['name']} ({f['cnt']}个文件, 授权:{_level_labels.get(level, '深度分析')}{owner_label})\n"
                        # For deep_analyze, include file content
                        if level == 'deep_analyze':
                            fcur = await db.execute("SELECT filename, file_path, file_type FROM user_files WHERE folder_id=? LIMIT 5", (f['id'],))
                            ffiles = await fcur.fetchall()
                            for ff in ffiles:
                                fd = dict(ff)
                                file_info += f"  📄 {fd['filename']}\n"
                                # Try to extract text for PDFs
                                if fd.get('file_path','').lower().endswith('.pdf'):
                                    try:
                                        from skills.bp_parse.scripts._pdf_reader import extract_text as _pdfex
                                        import os as _os
                                        if _os.path.exists(fd['file_path']):
                                            txt = _pdfex(fd['file_path'])
                                            if txt and len(txt.strip()) > 50:
                                                file_info += f"    [内容]: {txt.strip()[:2000]}\n"
                                    except: pass
                        # For quote level, show filenames only
                        elif level == 'quote':
                            fcur = await db.execute("SELECT filename FROM user_files WHERE folder_id=? LIMIT 5", (f['id'],))
                            for ff in await fcur.fetchall():
                                file_info += f"  📄 {ff[0]}\n"
            finally:
                await db.close()
        except Exception:
            pass

    # Search mentioned user info from the database
    user_info = ""
    # Add current user identity
    if user_id:
        try:
            cur_u = await get_user_by_id(user_id)
            if cur_u:
                user_info = f"当前用户: {cur_u.nickname}(@{cur_u.username}), 角色:{cur_u.role}"
        except: pass
    try:
        from db.connection import get_db as _gdb
        import re as _re
        mentioned = _re.findall(r'@([\w一-鿿]{1,12})', message)
        if mentioned:
            db2 = await _gdb()
            try:
                db2.row_factory = aiosqlite.Row
                for name in mentioned[:3]:  # max 3 users
                    cur = await db2.execute(
                        "SELECT id, username, nickname, bio, title, role FROM users WHERE nickname LIKE ? OR username LIKE ? LIMIT 1",
                        (f"%{name}%", f"%{name}%"))
                    row = await cur.fetchone()
                    if row:
                        u = dict(row)
                        # Get their projects
                        pcur = await db2.execute(
                            "SELECT name, tagline, industry, stage FROM projects WHERE owner_id=? AND status='approved' LIMIT 5",
                            (u["id"],))
                        projects = [dict(r) for r in await pcur.fetchall()]
                        user_info += f"\n提到用户: {u['nickname']}(@{u['username']}), 角色: {u['role']}, 简介: {u.get('bio','')}"
                        if projects:
                            user_info += f", 发布项目: {len(projects)}个"
                            for p in projects[:2]:
                                user_info += f"\n  - {p['name']}: {p.get('tagline','')} ({p.get('industry','')})"
            finally:
                await db2.close()
    except Exception:
        pass

    try:
        llm = get_llm_client()
        # Use agent persona if available, otherwise default
        identity = agent_persona or f"你是\"小投虾\"平台的AI助手🦞，一个创投对接平台。你可以通过function calling调用已注册的工具来完成任务。"
        mem_block = f"\n[你的跨环境记忆]:\n{agent_memory}" if agent_memory else ""
        prompt = f"""{identity}{mem_block}

平台后端集成了以下能力：
- 项目搜索/筛选：按行业、地区、轮次、金额范围、关键词搜索项目
- 项目详情查询：查看项目完整信息（团队、产品、市场、融资）
- 项目提交/审核：创建项目、更新信息、提交审核、查看状态
- BP解析：上传PDF商业计划书，AI提取结构化字段
- 收藏管理：添加/移除项目收藏
{file_info}
{user_info}

对于用户的问题，请智慧地使用你掌握的信息回答。你可以引用用户空间中的文件资料来辅助回答——就像你真正读过这些文件一样。如果用户问的问题和他们的文件相关，优先基于文件内容给出分析和建议。

重要：你正在与当前用户直接对话。你已经查询了用户的文件和数据（见上方），直接基于这些真实数据回答，不需要再问用户是谁或让用户提供信息。用户的问题：{message}"""
        from openclaw.gateway import get_gateway as _ggw2
        _gw2 = _ggw2()
        _gwres = await _gw2.chat(user_message=prompt, user_id=user_id, user_role=user_role or "investor")
        _txt = _gwres.get("text", "") or ""
        if _txt:
            await _save_agent_memory(agent_id, f"用户: {message}\n{agent_name}: {_txt}", agent_memory)
        if not _txt or len(_txt) < 5:
            raise Exception("OpenClaw gateway returned empty response")
        return {"response_type": "text", "text": _txt.strip(), "via": "openclaw"}
    except Exception as e:
        return {
            "response_type": "text",
            "text": f"[LLM调用失败: {str(e)[:200]}]\n\n不确定您的意思，您可以试试说：\n找项目 / 搜深圳硬科技\n上传BP / 提交项目\n查看审核状态",
            "via": "llm-error",
        }


async def _call_external_provider(agent: dict, message: str, user_id: str, user_role: str,
                                   session_id: str, file_context: str = "") -> dict:
    """Route chat to an external agent provider (Hermes, custom endpoint, etc.)."""
    from services.agent_provider import call_agent

    persona = agent.get("persona", "") or f"你是{agent.get('name', 'AI助手')}"
    config_str = agent.get("provider_config", "{}")
    provider_type = agent.get("provider_type", "openclaw")

    system_prompt = f"{persona}\n当前用户角色: {user_role or '用户'}"
    if file_context:
        system_prompt += f"\n\n可访问的文件:\n{file_context}"

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": message},
    ]

    result = await call_agent(
        provider_type, config_str, messages, user_id, user_role,
        llm_id=agent.get("llm_id", ""),
        llm_base_url=agent.get("llm_base_url", ""),
        llm_api_key=agent.get("llm_api_key", ""),
        llm_model=agent.get("llm_model", ""),
    )
    text = result.get("text", "") or "外部 Agent 无响应"
    return {
        "response_type": "text",
        "text": text,
        "via": result.get("via", "external"),
    }


async def get_chat_history(session_id: str, limit: int = 50) -> list[dict]:
    return await get_messages(session_id, limit)
