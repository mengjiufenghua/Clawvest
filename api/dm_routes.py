"""Direct message API routes."""
import uuid, json
from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from auth.middleware import get_current_user
from auth.jwt_handler import verify_token
from models.user import User
from models.friendship import are_friends

router = APIRouter(prefix="/api/dm", tags=["dm"])

dm_connections: dict[str, dict[str, WebSocket]] = {}  # user_id -> {other_user_id: ws}


@router.get("/history/{user_id}")
async def get_history(user_id: str, user: User = Depends(get_current_user), before_id: str = Query(default=""), limit: int = Query(default=50)):
    from db.connection import get_db
    db = await get_db()
    try:
        db.row_factory = __import__("aiosqlite").Row
        if before_id:
            cur = await db.execute(
                "SELECT dm.*, u.username, u.nickname FROM direct_messages dm LEFT JOIN users u ON dm.from_uid=u.id WHERE ((dm.from_uid=? AND dm.to_uid=?) OR (dm.from_uid=? AND dm.to_uid=?)) AND dm.id < ? ORDER BY dm.created_at DESC LIMIT ?",
                (user.id, user_id, user_id, user.id, before_id, limit))
        else:
            cur = await db.execute(
                "SELECT dm.*, u.username, u.nickname FROM direct_messages dm LEFT JOIN users u ON dm.from_uid=u.id WHERE (dm.from_uid=? AND dm.to_uid=?) OR (dm.from_uid=? AND dm.to_uid=?) ORDER BY dm.created_at DESC LIMIT ?",
                (user.id, user_id, user_id, user.id, limit))
        return {"messages": list(reversed([dict(r) for r in await cur.fetchall()]))}
    finally:
        await db.close()


@router.post("/send")
async def send_dm(body: dict, user: User = Depends(get_current_user)):
    to_uid = body.get("to_uid", "")
    content = body.get("content", "")
    if not to_uid or not content:
        raise HTTPException(400, detail="缺少接收者或消息内容")
    from db.connection import get_db
    db = await get_db()
    try:
        mid = str(uuid.uuid4())
        now = str(__import__("datetime").datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ"))
        await db.execute("INSERT INTO direct_messages (id,from_uid,to_uid,content,created_at) VALUES (?,?,?,?,?)",
                         (mid, user.id, to_uid, content, now))
        await db.commit()
        msg = {"id": mid, "from_uid": user.id, "to_uid": to_uid, "content": content, "created_at": now,
               "sender": {"id": user.id, "nickname": user.nickname, "username": user.username}}
        # Push via WebSocket
        for uid in (user.id, to_uid):
            conns = dm_connections.get(uid, {})
            other = to_uid if uid == user.id else user.id
            ws = conns.get(other)
            if ws:
                try:
                    await ws.send_json({"type": "dm", "message": msg})
                except: pass
        return {"message": msg}
    finally:
        await db.close()


@router.websocket("/ws/{other_uid}")
async def dm_ws(websocket: WebSocket, other_uid: str):
    token = websocket.query_params.get("token", "")
    payload = verify_token(token)
    if payload is None:
        await websocket.close(code=4001)
        return
    uid = payload.user_id
    dm_connections.setdefault(uid, {})[other_uid] = websocket
    await websocket.accept()
    try:
        while True:
            raw = await websocket.receive_text()
            data = json.loads(raw)
            content = data.get("content", "")
            if not content: continue
            from db.connection import get_db
            db = await get_db()
            try:
                mid = str(uuid.uuid4())
                now = str(__import__("datetime").datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ"))
                await db.execute("INSERT INTO direct_messages (id,from_uid,to_uid,content,created_at) VALUES (?,?,?,?,?)",
                                 (mid, uid, other_uid, content, now))
                await db.commit()
                msg = {"id": mid, "from_uid": uid, "to_uid": other_uid, "content": content, "created_at": now,
                       "sender": {"id": uid, "nickname": payload.user_id, "username": ""}}
                for target_uid in (uid, other_uid):
                    conns = dm_connections.get(target_uid, {})
                    peer = other_uid if target_uid == uid else uid
                    ws2 = conns.get(peer)
                    if ws2:
                        try: await ws2.send_json({"type":"dm","message":msg})
                        except: pass
            finally:
                await db.close()
    except WebSocketDisconnect:
        dm_connections.get(uid, {}).pop(other_uid, None)
    except Exception:
        dm_connections.get(uid, {}).pop(other_uid, None)
