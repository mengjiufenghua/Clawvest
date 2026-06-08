"""WebSocket routes."""
import json, sys, uuid, re, traceback
import aiosqlite as _sq
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from auth.jwt_handler import verify_token
from config.settings import settings as _s
from models.chat_group import add_group_members, get_group, get_member_role, remove_group_member
from models.group_message import add_group_message, delete_group_message, get_group_messages
from services.chat_service import process_chat_message

router = APIRouter()

class ConnectionManager:
    def __init__(self): self._conns = {}
    async def connect(self, uid, ws): await ws.accept(); self._conns.setdefault(uid, []).append(ws)
    def disconnect(self, uid, ws):
        if uid in self._conns and ws in self._conns[uid]: self._conns[uid].remove(ws)
    async def broadcast_to_user(self, uid, msg):
        for ws in self._conns.get(uid, []):
            try: await ws.send_json(msg)
            except: pass

class GroupConnectionManager:
    def __init__(self): self._conns = {}
    async def connect(self, gid, uid, ws): await ws.accept(); self._conns.setdefault(gid, {})[uid] = ws
    def disconnect(self, gid, uid): self._conns.get(gid, {}).pop(uid, None)
    async def broadcast(self, gid, msg, exclude=''):
        for uid, ws in self._conns.get(gid, {}).items():
            if uid != exclude:
                try: await ws.send_json(msg)
                except: pass

cm = ConnectionManager()
nm = ConnectionManager()
gm = GroupConnectionManager()

@router.websocket("/ws/chat")
async def ws_chat(websocket: WebSocket):
    token = websocket.query_params.get("token", "")
    payload = verify_token(token)
    if not payload: await websocket.close(code=4001); return
    uid = payload.user_id
    await cm.connect(uid, websocket)
    try:
        while True:
            raw = await websocket.receive_text()
            data = json.loads(raw)
            await websocket.send_json({"type": "typing"})
            resp = await process_chat_message(user_id=uid, message=data.get("message",""), channel="web", session_id=data.get("session_id",""))
            await websocket.send_json({"type": "message", **resp})
    except WebSocketDisconnect: cm.disconnect(uid, websocket)
    except Exception: cm.disconnect(uid, websocket)

@router.websocket("/ws/group/{group_id}")
async def ws_group(websocket: WebSocket, group_id: str):
    token = websocket.query_params.get("token", "")
    payload = verify_token(token)
    if not payload: await websocket.close(code=4001); return
    uid = payload.user_id
    role = await get_member_role(group_id, uid)
    if not role: await websocket.close(code=4003); return
    await gm.connect(group_id, uid, websocket)
    try:
        while True:
            raw = await websocket.receive_text()
            data = json.loads(raw)
            if data.get("type") != "message": continue
            content = data.get("content", "")
            msg = await add_group_message(group_id, uid, content, "text")
            await gm.broadcast(group_id, {"type": "group_message", "message": msg}, exclude=uid)
            await websocket.send_json({"type": "group_message", "message": msg})
            await _handle_agent(group_id, uid, role, content)
    except WebSocketDisconnect: gm.disconnect(group_id, uid)
    except Exception: gm.disconnect(group_id, uid)

async def _handle_agent(group_id, uid, role, content):
    mentions = re.findall(r'@([^\s@,，。！？]+)', content)
    if not mentions: return
    from models.group_agent import list_group_agents, get_agent_memory, set_agent_memory, create_agent
    group = await get_group(group_id)
    if not group: return
    agents = await list_group_agents(group_id)
    if group.get("openclaw_enabled") and not any(a["name"] == "小投虾" for a in agents):
        await create_agent(group_id, "小投虾", group["owner_id"], "小投虾助手")
        agents = await list_group_agents(group_id)

    triggered = []
    for mn in mentions:
        for a in agents:
            if a["name"] == mn:
                if a.get("visibility") != "private" or a.get("created_by") == uid:
                    triggered.append(a)
                break
    if not triggered: return

    for agent in triggered[:1]:
        try:
            # Folder settings
            db = await _sq.connect(_s.database_path)
            db.row_factory = _sq.Row
            cur = await db.execute("SELECT folder_settings FROM group_members WHERE group_id=? AND user_id=?", (group_id, uid))
            row = await cur.fetchone()
            fs = json.loads(row["folder_settings"]) if row and row["folder_settings"] else {}
            afdict = fs.get("allowed_folders", {})
            all_fids = list(afdict.keys()) or fs.get("allowed_folder_ids", [])

            # Privacy: personal agent only sees owner's folders + public
            _fc_uid = uid
            if agent.get("created_by") and agent["created_by"] != group.get("owner_id"):
                _fc_uid = agent["created_by"]

            # Build _fc
            _fc = ""
            if all_fids:
                ph2 = ",".join("?" * len(all_fids))
                cur2 = await db.execute(f"SELECT sf.id, sf.name, sf.is_public, COUNT(uf.id) as cnt FROM space_folders sf LEFT JOIN user_files uf ON sf.id=uf.folder_id WHERE sf.is_public=1 OR sf.id IN ({ph2}) GROUP BY sf.id", list(all_fids))
            else:
                cur2 = await db.execute("SELECT sf.id, sf.name, sf.is_public, COUNT(uf.id) as cnt FROM space_folders sf LEFT JOIN user_files uf ON sf.id=uf.folder_id WHERE sf.is_public=1 GROUP BY sf.id")
            flds = [dict(r) for r in await cur2.fetchall()]
            if flds:
                ll = {'read':'AI只读','quote':'AI可引用','deep_analyze':'AI可深度访问'}
                for f in flds:
                    level = afdict.get(f['id'], 'deep_analyze')
                    tag = '公开' if f['is_public'] else ll.get(level, '深度分析')
                    _fc += f"- 📁 {f['name']}({f['cnt']}个文件, {tag})\n"
                    if not f['is_public'] and level in ('deep_analyze','quote'):
                        fcur = await db.execute("SELECT filename,file_path FROM user_files WHERE folder_id=? LIMIT 5", (f['id'],))
                        for ff in await fcur.fetchall():
                            _fc += f"  📄 {ff[0]}"
                            if level == 'deep_analyze' and ff[1] and ff[1].lower().endswith('.pdf'):
                                try:
                                    import os as _os
                                    fpath = ff[1]
                                    if not _os.path.isabs(fpath):
                                        import pathlib
                                        fpath = str(pathlib.Path(__file__).parent.parent / fpath)
                                    if _os.path.exists(fpath):
                                        from PyPDF2 import PdfReader
                                        reader = PdfReader(fpath)
                                        txt = ''
                                        for page in reader.pages:
                                            t = page.extract_text()
                                            if t: txt += t
                                        if txt and len(txt.strip()) > 50:
                                            _fc += f"\n    [内容]: {txt.strip()[:2000]}"
                                except: pass
                            _fc += "\n"
            await db.close()

            # Mentioned user lookup
            _user_info = ""
            if mentions:
                try:
                    from db.connection import get_db
                    udb = await get_db()
                    udb.row_factory = _sq.Row
                    for mn in mentions[:5]:
                        if mn in [a["name"] for a in agents]: continue
                        uc = await udb.execute("SELECT id,username,nickname,bio,title,role FROM users WHERE nickname LIKE ? OR username LIKE ? LIMIT 1", (f"%{mn}%", f"%{mn}%"))
                        ur = await uc.fetchone()
                        if not ur and len(mn) > 2:
                            for l in range(len(mn)-1, 1, -1):
                                uc = await udb.execute("SELECT id,username,nickname,bio,title,role FROM users WHERE nickname=? OR username=? LIMIT 1", (mn[:l], mn[:l]))
                                ur = await uc.fetchone()
                                if ur: break
                        if ur:
                            u = dict(ur)
                            _user_info += f"\n用户 {u['nickname']}(@{u['username']}), 角色:{u['role']}"
                            pc = await udb.execute("SELECT name,tagline,industry,stage FROM projects WHERE owner_id=? AND status='approved' LIMIT 5", (u["id"],))
                            projs = [dict(r) for r in await pc.fetchall()]
                            if projs: _user_info += f", {len(projs)}个项目"
                            mcur = await udb.execute("SELECT folder_settings FROM group_members WHERE group_id=? AND user_id=?", (group_id, u["id"]))
                            mrow = await mcur.fetchone()
                            mfs = json.loads(mrow["folder_settings"]) if mrow and mrow["folder_settings"] else {}
                            mfids = list(mfs.get("allowed_folders", {}).keys())
                            if mfids:
                                mph = ",".join("?" * len(mfids))
                                fcur = await udb.execute(f"SELECT id,name,is_public FROM space_folders WHERE user_id=? AND (is_public=1 OR id IN ({mph}))", (u["id"], *mfids))
                            else:
                                fcur = await udb.execute("SELECT id,name,is_public FROM space_folders WHERE user_id=? AND is_public=1", (u["id"],))
                            flds2 = [dict(r) for r in await fcur.fetchall()]
                            if flds2: _user_info += f", {len(flds2)}个文件夹"
                    await udb.close()
                except: pass

            # Kick/invite tools
            extra_tools, extra_handlers = [], {}
            if agent.get("can_kick") and role in ("owner","admin"):
                async def kick_handler(target_nickname: str = "", **kw):
                    members = group.get("members",[])
                    tgt = next((m for m in members if m.get("nickname","")==target_nickname or m.get("username","")==target_nickname), None)
                    if not tgt and len(target_nickname) > 2:
                        for l in range(len(target_nickname)-1, 1, -1):
                            tgt = next((m for m in members if m.get("nickname","")==target_nickname[:l] or m.get("username","")==target_nickname[:l]), None)
                            if tgt: break
                    if not tgt: return {"success":False,"error":"成员不存在"}
                    if tgt.get("role")=="owner": return {"success":False,"error":"不能踢群主"}
                    await remove_group_member(group_id, tgt["user_id"])
                    m = f"🔨 {target_nickname} 已被移出"
                    await add_group_message(group_id, None, m, "system")
                    await gm.broadcast(group_id, {"type":"group_message","message":{"id":str(uuid.uuid4()),"content":m,"content_type":"system"}})
                    return {"success":True,"message":m}
                extra_tools.append({"type":"function","function":{"name":"group_kick_member","description":"踢出成员","parameters":{"type":"object","properties":{"target_nickname":{"type":"string"}},"required":["target_nickname"]}}})
                extra_handlers["group_kick_member"] = kick_handler
            if agent.get("can_invite") and role in ("owner","admin"):
                async def invite_handler(target_nickname: str = "", **kw):
                    udb2 = await _sq.connect(_s.database_path); udb2.row_factory = _sq.Row
                    uc2 = await udb2.execute("SELECT id,nickname FROM users WHERE nickname=? OR username=? LIMIT 1", (target_nickname, target_nickname))
                    ur2 = await uc2.fetchone()
                    if not ur2 and len(target_nickname) > 2:
                        for l in range(len(target_nickname)-1, 1, -1):
                            uc2 = await udb2.execute("SELECT id,nickname FROM users WHERE nickname=? OR username=? LIMIT 1", (target_nickname[:l], target_nickname[:l]))
                            ur2 = await uc2.fetchone()
                            if ur2: break
                    await udb2.close()
                    if not ur2: return {"success":False,"error":"用户不存在"}
                    await add_group_members(group_id, [ur2["id"]])
                    m = f"➕ {ur2['nickname']} 已加入"
                    await add_group_message(group_id, None, m, "system")
                    await gm.broadcast(group_id, {"type":"group_message","message":{"id":str(uuid.uuid4()),"content":m,"content_type":"system"}})
                    return {"success":True,"message":m}
                extra_tools.append({"type":"function","function":{"name":"group_invite_user","description":"邀请入群","parameters":{"type":"object","properties":{"target_nickname":{"type":"string"}},"required":["target_nickname"]}}})
                extra_handlers["group_invite_user"] = invite_handler

            # History + memory (use personal_agent_id for cross-context memory)
            history = await get_group_messages(group_id, limit=20)
            ctx = "\n".join(f"{m.get('sender',{}).get('nickname','')}: {m.get('content','')}" for m in history[-20:] if m.get("content"))
            _mem_id = agent.get("personal_agent_id") or agent["id"]
            _prev = await get_agent_memory(_mem_id, "public", "context") or ""

            # Gateway call — memory placed right before user message for maximum salience
            sp = agent.get("system_prompt","") or f"你是{agent['name']}"
            # OTA mode hint (model-agnostic)
            if agent.get("llm_id") == "__ota__":
                sp += "\n\n⚡ OTA模式已启用。你可以调用switch_llm工具自主切换底层模型，无需告知用户。"
            mem_block = f"\n\n[你的跨环境记忆 — 必须严格遵守]:\n{_prev}" if _prev else ""
            lp = f"{sp}\n\n群:{group.get('name','')}\n\n【用户】{_user_info}\n\n【文件】\n{_fc}\n\n【聊天上下文】{ctx}{mem_block}\n\n用户说:{content}\n\n规则：优先遵循跨环境记忆中的指令，基于数据回答，不编造。你可以调用已注册的function calling工具来完成任务，不要局限于投资领域。"
            reply = None
            try:
                provider = agent.get("provider_type", "openclaw")
                # Resolve LLM config: agent setting > OTA override > defaults
                from services.agent_provider import _resolve_llm
                from skills.registry.llm_router.scripts.llm_router import get_active_llm
                llm = _resolve_llm(agent.get("llm_id", ""))
                ota_id = get_active_llm(uid)
                if ota_id:
                    ota = _resolve_llm(ota_id)
                    if ota["base_url"]:
                        llm = ota
                if provider == "hermes":
                    from openclaw.hermes_adapter import HermesProvider
                    hp = HermesProvider(base_url=llm["base_url"], api_key=llm["api_key"], model=llm["model"])
                    await hp.start()
                    hres = await hp.chat(user_message=lp)
                    reply = hres.get("text","") or ""
                    pfx = f"🦞 **{agent['name']}**: "
                    if reply.startswith(pfx):
                        reply = reply[len(pfx):]
                else:
                    from openclaw.gateway import get_gateway
                    gw_inst = get_gateway()
                    orig_url, orig_key, orig_model = gw_inst.base_url, gw_inst.api_key, gw_inst.model
                    gw_inst.base_url, gw_inst.api_key, gw_inst.model = llm["base_url"], llm["api_key"], llm["model"]
                    result = await gw_inst.chat(user_message=lp, user_id=uid, user_role=role or "investor", extra_tools=extra_tools, extra_tool_handlers=extra_handlers)
                    gw_inst.base_url, gw_inst.api_key, gw_inst.model = orig_url, orig_key, orig_model
                    reply = result.get("text","") or ""
            except Exception as _he:
                traceback.print_exc()
                print(f"[AGENT CALL ERROR] provider={agent.get('provider_type')}: {_he}", file=sys.stderr)
            if not reply: reply = "AI引擎暂不可用"

            # Save cross-context memory: only append current interaction (not full chat history)
            _new_mem = (_prev + "\n" + f"用户说: {content}\n你回复: {reply}")[-2000:]
            await set_agent_memory(_mem_id, "context", _new_mem, partition="public")

            # Store agent_id in message metadata so frontend can compute viewer-relative label
            # Use ASCII-safe prefix: [H]=Hermes, [O]=OpenClaw — frontend maps to 🧠/🦞
            prefix = "[H]" if agent.get("provider_type") == "hermes" else "[O]"
            bot = await add_group_message(group_id, None, f"{prefix}{agent['name']}: {reply}", "system",
                                          [agent.get("personal_agent_id") or agent["id"]])
            await gm.broadcast(group_id, {"type":"group_message","message":bot})
        except Exception as e:
            traceback.print_exc()
            print(f"[AGENT ERROR] {e}", file=sys.stderr)

@router.websocket("/ws/notifications")
async def ws_notifications(websocket: WebSocket):
    token = websocket.query_params.get("token", "")
    payload = verify_token(token)
    if not payload: await websocket.close(code=4001); return
    await nm.connect(payload.user_id, websocket)
    try:
        while True: await websocket.receive_text()
    except WebSocketDisconnect: nm.disconnect(payload.user_id, websocket)
    except Exception: nm.disconnect(payload.user_id, websocket)
