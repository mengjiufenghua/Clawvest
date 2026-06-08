"""Favorites API routes."""

from fastapi import APIRouter, Depends, HTTPException, Query

from auth.middleware import get_current_user
from models.favorite import add_favorite, is_favorited, list_favorites, remove_favorite
from models.user import User

router = APIRouter(tags=["favorites"])


@router.post("/api/projects/{project_id}/favorite")
async def add_fav(project_id: str, user: User = Depends(get_current_user)):
    ok = await add_favorite(user.id, project_id)
    if not ok:
        raise HTTPException(500, detail="Failed to add favorite")
    return {"favorited": True}


@router.delete("/api/projects/{project_id}/favorite")
async def remove_fav(project_id: str, user: User = Depends(get_current_user)):
    ok = await remove_favorite(user.id, project_id)
    if not ok:
        raise HTTPException(500, detail="Failed to remove favorite")
    return {"favorited": False}


@router.get("/api/projects/{project_id}/favorite")
async def check_fav(project_id: str, user: User = Depends(get_current_user)):
    fav = await is_favorited(user.id, project_id)
    return {"favorited": fav}


@router.get("/api/favorites")
async def my_favorites(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=48),
    user: User = Depends(get_current_user),
):
    items, total = await list_favorites(user.id, page, page_size)
    return {"items": items, "total": total, "page": page, "page_size": page_size}
