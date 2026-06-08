"""User search & profile API routes."""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from auth.middleware import get_current_user
from models.user import User, get_user_by_id, search_users
from models.friendship import are_friends, friend_count
from models.project import list_projects_by_owner
from models.chat_group import group_count_for_user

router = APIRouter(prefix="/api/users", tags=["users"])


class UpdateProfileBody(BaseModel):
    nickname: str = Field(default="")
    bio: str = Field(default="")
    title: str = Field(default="")


@router.get("/search")
async def search(q: str = Query(default=""), user: User = Depends(get_current_user)):
    items = await search_users(q)
    return {"items": items}


@router.get("/{user_id}/profile")
async def view_profile(user_id: str, user: User = Depends(get_current_user)):
    target = await get_user_by_id(user_id)
    if target is None:
        raise HTTPException(404, detail="用户不存在")
    projects = await list_projects_by_owner(user_id)
    f_count = await friend_count(user_id)
    g_count = await group_count_for_user(user_id)
    is_friend = await are_friends(user.id, user_id)
    return {
        "user": {"id": target.id, "username": target.username, "nickname": target.nickname,
                 "avatar_url": target.avatar_url, "bio": target.bio, "title": target.title,
                 "role": target.role, "created_at": target.created_at},
        "projects": projects,
        "friend_count": f_count,
        "group_count": g_count,
        "is_friend": is_friend,
    }


@router.get("/profile", tags=["profile"])
async def my_profile(user: User = Depends(get_current_user)):
    projects = await list_projects_by_owner(user.id)
    f_count = await friend_count(user.id)
    g_count = await group_count_for_user(user.id)
    return {
        "user": {"id": user.id, "username": user.username, "nickname": user.nickname,
                 "avatar_url": user.avatar_url, "bio": user.bio, "title": user.title,
                 "role": user.role, "created_at": user.created_at},
        "projects": projects,
        "friend_count": f_count,
        "group_count": g_count,
    }


@router.put("/profile", tags=["profile"])
async def update_profile(body: UpdateProfileBody, user: User = Depends(get_current_user)):
    from models.user import update_user_profile
    await update_user_profile(user.id, body.nickname, body.bio, body.title)
    return {"ok": True}
