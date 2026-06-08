"""User file space API routes — files + folders + avatar."""
import uuid, aiosqlite, os
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, File, UploadFile, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel

from auth.middleware import get_current_user
from db.connection import get_db
from models.user import User
from models.user_file import create_user_file, delete_user_file, get_user_file, list_user_files
from adapters.file_storage.local import get_file_storage

router = APIRouter(prefix="/api/space", tags=["space"])
MAX_SIZE_MB = 50
MAX_SIZE_BYTES = MAX_SIZE_MB * 1024 * 1024

def _splitext(filename: str) -> tuple[str, str]:
    root, ext = os.path.splitext(filename)
    return root, ext


# ===== File CRUD =====

@router.get("")
async def list_files(page: int = Query(default=1, ge=1), page_size: int = Query(default=50, ge=1, le=200),
                     folder_id: str = Query(default=""), user: User = Depends(get_current_user)):
    items, total = await list_user_files(user.id, page, page_size)
    # filter by folder if specified
    if folder_id:
        items = [f for f in items if f.get("folder_id") == folder_id]
        total = len(items)
    else:
        items = [f for f in items if not f.get("folder_id")]
        total = len(items)
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.post("/upload")
async def upload_file(file: UploadFile = File(...), user: User = Depends(get_current_user)):
    content = await file.read()
    if len(content) > MAX_SIZE_BYTES:
        raise HTTPException(400, detail=f"文件不能超过{MAX_SIZE_MB}MB")
    storage = get_file_storage()
    filename = file.filename or "untitled"
    existing, _ = await list_user_files(user.id, page=1, page_size=9999)
    existing_names = {f["filename"] for f in existing}
    base, ext = _splitext(filename)
    counter = 1
    while filename in existing_names:
        filename = f"{base}({counter}){ext}"
        counter += 1
    file_path = await storage.save(content, filename)
    full_path = storage.get_path(file_path)
    uf = await create_user_file(user.id, filename, full_path, len(content), file.content_type or "")
    if uf is None:
        raise HTTPException(500, detail="保存文件记录失败")
    return uf.to_dict()


@router.delete("/{file_id}")
async def delete_file(file_id: str, user: User = Depends(get_current_user)):
    ok = await delete_user_file(file_id, user.id)
    if not ok:
        raise HTTPException(404, detail="文件不存在或无权删除")
    return {"ok": True}


@router.get("/{file_id}/download")
async def download_file(file_id: str, user: User = Depends(get_current_user)):
    uf = await get_user_file(file_id)
    if uf is None or uf.user_id != user.id:
        raise HTTPException(404, detail="文件不存在")
    if not os.path.exists(uf.file_path):
        raise HTTPException(404, detail="文件已被清理")
    return FileResponse(uf.file_path, filename=uf.filename)


# ===== Folders =====

class CreateFolderBody(BaseModel): name: str
class UpdateFolderBody(BaseModel):
    name: str | None = None
    is_public: int | None = None
    allow_ai: int | None = None
class MoveFileBody(BaseModel): folder_id: str | None = None


@router.get("/folders")
async def list_folders(user: User = Depends(get_current_user)):
    db = await get_db()
    try:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM space_folders WHERE user_id = ? ORDER BY created_at DESC", (user.id,))
        folders = [dict(r) for r in await cur.fetchall()]
        for f in folders:
            cur = await db.execute("SELECT COUNT(*) as cnt FROM user_files WHERE folder_id = ?", (f["id"],))
            row = await cur.fetchone()
            f["file_count"] = row["cnt"] if row else 0
        return {"items": folders}
    finally:
        await db.close()


@router.post("/folders")
async def create_folder(body: CreateFolderBody, user: User = Depends(get_current_user)):
    db = await get_db()
    try:
        fid = str(uuid.uuid4())
        now = datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ")
        await db.execute("INSERT INTO space_folders (id, user_id, name, created_at) VALUES (?,?,?,?)", (fid, user.id, body.name, now))
        await db.commit()
        return {"id": fid, "name": body.name, "is_public": 0, "file_count": 0, "created_at": now}
    finally:
        await db.close()


@router.put("/folders/{folder_id}")
async def update_folder(folder_id: str, body: UpdateFolderBody, user: User = Depends(get_current_user)):
    db = await get_db()
    try:
        cur = await db.execute("SELECT user_id FROM space_folders WHERE id = ?", (folder_id,))
        row = await cur.fetchone()
        if not row or row[0] != user.id:
            raise HTTPException(404, detail="文件夹不存在")
        if body.name is not None:
            await db.execute("UPDATE space_folders SET name = ? WHERE id = ?", (body.name, folder_id))
        if body.is_public is not None:
            await db.execute("UPDATE space_folders SET is_public = ? WHERE id = ?", (body.is_public, folder_id))
        await db.commit()
        return {"ok": True}
    finally:
        await db.close()


@router.delete("/folders/{folder_id}")
async def delete_folder(folder_id: str, user: User = Depends(get_current_user)):
    db = await get_db()
    try:
        cur = await db.execute("SELECT user_id FROM space_folders WHERE id = ?", (folder_id,))
        row = await cur.fetchone()
        if not row or row[0] != user.id:
            raise HTTPException(404, detail="文件夹不存在")
        await db.execute("UPDATE user_files SET folder_id = NULL WHERE folder_id = ?", (folder_id,))
        await db.execute("DELETE FROM space_folders WHERE id = ?", (folder_id,))
        await db.commit()
        return {"ok": True}
    finally:
        await db.close()


@router.put("/files/{file_id}/move")
async def move_file(file_id: str, body: MoveFileBody, user: User = Depends(get_current_user)):
    db = await get_db()
    try:
        cur = await db.execute("SELECT user_id FROM user_files WHERE id = ?", (file_id,))
        row = await cur.fetchone()
        if not row or row[0] != user.id:
            raise HTTPException(404, detail="文件不存在")
        fid = body.folder_id if body.folder_id else None
        if fid:
            cur = await db.execute("SELECT user_id FROM space_folders WHERE id = ?", (fid,))
            fr = await cur.fetchone()
            if not fr or fr[0] != user.id:
                raise HTTPException(404, detail="文件夹不存在")
        await db.execute("UPDATE user_files SET folder_id = ? WHERE id = ?", (fid, file_id))
        await db.commit()
        return {"ok": True}
    finally:
        await db.close()


# ===== Avatar =====

@router.post("/avatar")
async def upload_avatar(file: UploadFile = File(...), user: User = Depends(get_current_user)):
    content = await file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(400, detail="头像不能超过5MB")
    storage = get_file_storage()
    avatar_path = await storage.save(content, f"avatar_{user.id}.png")
    full_path = storage.get_path(avatar_path)
    db = await get_db()
    try:
        await db.execute("UPDATE users SET avatar_url = ?, updated_at = ? WHERE id = ?", (full_path, datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ"), user.id))
        await db.commit()
        return {"avatar_url": full_path}
    finally:
        await db.close()

# ===== AI accessible files =====

@router.get("/ai-accessible")
async def ai_accessible_files(user: User = Depends(get_current_user)):
    """Return files the AI assistant can access. Includes: public folders + private folders with allow_ai=1."""
    db = await get_db()
    try:
        db.row_factory = aiosqlite.Row
        # Get all folders accessible by AI for this user
        cur = await db.execute(
            "SELECT * FROM space_folders WHERE user_id = ? AND (is_public = 1 OR allow_ai = 1)",
            (user.id,))
        folders = [dict(r) for r in await cur.fetchall()]
        files = []
        for fld in folders:
            cur = await db.execute(
                "SELECT * FROM user_files WHERE folder_id = ?", (fld["id"],))
            for r in await cur.fetchall():
                d = dict(r)
                d["folder_name"] = fld["name"]
                d["folder_is_public"] = fld["is_public"]
                files.append(d)
        return {"folders": folders, "files": files}
    finally:
        await db.close()
