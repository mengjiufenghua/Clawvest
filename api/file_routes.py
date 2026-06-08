"""File upload and download routes."""

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse

from adapters.file_storage.local import LocalFileStorage, get_file_storage
from auth.middleware import get_current_user
from models.user import User

router = APIRouter(prefix="/api/files", tags=["files"])

ALLOWED_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "application/vnd.ms-powerpoint",
}
MAX_SIZE_MB = 50
MAX_SIZE_BYTES = MAX_SIZE_MB * 1024 * 1024


@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
):
    if file.content_type and file.content_type not in ALLOWED_TYPES:
        raise HTTPException(400, detail="只支持 PDF/PPT 格式文件")

    content = await file.read()
    if len(content) > MAX_SIZE_BYTES:
        raise HTTPException(400, detail=f"文件不能超过{MAX_SIZE_MB}MB，建议压缩后上传")

    storage = get_file_storage()
    filename = file.filename or "untitled"
    file_id = await storage.save(content, filename)

    return {
        "file_id": file_id,
        "filename": filename,
        "size": len(content),
    }


@router.get("/{file_id:path}")
async def download_file(
    file_id: str,
    expires: int = Query(default=0),
    sig: str = Query(default=""),
):
    storage = get_file_storage()
    path = storage.get_path(file_id)
    import os
    if not os.path.exists(path):
        raise HTTPException(404, detail="File not found")

    if expires and sig:
        if not storage.verify_signed_url(file_id, expires, sig):
            raise HTTPException(403, detail="Invalid or expired signature")

    return FileResponse(path)
