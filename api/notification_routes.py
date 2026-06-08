"""Notifications API routes."""

from fastapi import APIRouter, Depends, HTTPException, Query

from auth.middleware import get_current_user
from models.notification import count_unread, list_notifications, mark_all_read, mark_read
from models.user import User

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


@router.get("")
async def get_notifications(
    unread_only: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(get_current_user),
):
    items, total = await list_notifications(user.id, unread_only, page, page_size)
    unread_count = await count_unread(user.id)
    return {"items": items, "total": total, "unread_count": unread_count,
            "page": page, "page_size": page_size}


@router.put("/{notification_id}/read")
async def read_notification(notification_id: str, user: User = Depends(get_current_user)):
    await mark_read(notification_id)
    return {"ok": True}


@router.put("/read-all")
async def read_all(user: User = Depends(get_current_user)):
    await mark_all_read(user.id)
    return {"ok": True}
