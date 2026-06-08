"""Friend system API routes."""
import uuid
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from auth.middleware import get_current_user
from models.user import User
from models.friend_request import (
    accept_request, create_request, is_pending, list_requests, reject_request,
)
from models.friendship import are_friends, list_friends, remove_friendship

router = APIRouter(prefix="/api/friends", tags=["friends"])


class RequestBody(BaseModel):
    to_user_id: str
    message: str = ""


@router.post("/request")
async def send_request(body: RequestBody, user: User = Depends(get_current_user)):
    if body.to_user_id == user.id:
        raise HTTPException(400, detail="不能添加自己")
    if await are_friends(user.id, body.to_user_id):
        raise HTTPException(400, detail="已经是好友")
    if await is_pending(user.id, body.to_user_id):
        raise HTTPException(400, detail="已发送过申请，请等待对方处理")
    result = await create_request(user.id, body.to_user_id, body.message)
    if result is None:
        raise HTTPException(500, detail="发送失败")
    return result


@router.get("/requests")
async def get_requests(user: User = Depends(get_current_user)):
    result = await list_requests(user.id)
    return result


@router.put("/requests/{req_id}/accept")
async def accept(req_id: str, user: User = Depends(get_current_user)):
    ok = await accept_request(req_id)
    if not ok:
        raise HTTPException(404, detail="申请不存在或已处理")
    return {"ok": True}


@router.put("/requests/{req_id}/reject")
async def reject(req_id: str, user: User = Depends(get_current_user)):
    ok = await reject_request(req_id)
    if not ok:
        raise HTTPException(404, detail="申请不存在")
    return {"ok": True}


@router.get("")
async def my_friends(user: User = Depends(get_current_user)):
    return {"items": await list_friends(user.id)}


@router.delete("/{friend_id}")
async def remove_friend(friend_id: str, user: User = Depends(get_current_user)):
    await remove_friendship(user.id, friend_id)
    return {"ok": True}
