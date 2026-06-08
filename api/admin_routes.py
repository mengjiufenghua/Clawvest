"""Admin routes for project review. Admin-only access."""

from fastapi import APIRouter, Depends, HTTPException

from auth.middleware import get_current_user
from models.project import Project, get_project_by_id, update_project_status
from models.user import User

router = APIRouter(prefix="/api/admin", tags=["admin"])


def require_admin(user: User = Depends(get_current_user)):
    if user.role != "admin":
        raise HTTPException(403, detail="需要管理员权限")
    return user


async def _list_all():
    from db.connection import get_db
    db = await get_db()
    try:
        async with db.execute("SELECT * FROM projects ORDER BY created_at DESC") as cur:
            rows = await cur.fetchall()
        return [Project(**dict(r)).card_dict() for r in rows]
    finally:
        await db.close()


@router.get("/projects/pending")
async def list_pending(admin: User = Depends(require_admin)):
    items = await _list_all()
    pending = [p for p in items if p.get("status") in ("pending", "draft")]
    return {"items": pending, "total": len(pending)}


@router.get("/projects/all")
async def list_all(admin: User = Depends(require_admin)):
    items = await _list_all()
    return {"items": items, "total": len(items)}


@router.put("/projects/{project_id}/approve")
async def approve_project(project_id: str, admin: User = Depends(require_admin)):
    project = await get_project_by_id(project_id)
    if project is None:
        raise HTTPException(404, detail="项目不存在")
    await update_project_status(project_id, "approved")
    return {"status": "approved"}


@router.put("/projects/{project_id}/reject")
async def reject_project(project_id: str, admin: User = Depends(require_admin)):
    project = await get_project_by_id(project_id)
    if project is None:
        raise HTTPException(404, detail="项目不存在")
    await update_project_status(project_id, "rejected")
    return {"status": "rejected"}
