"""Auth API routes: register, login, role, me."""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from auth.jwt_handler import create_token
from auth.middleware import get_current_user
from models.user import User, create_user, get_user_by_username, update_user_role

router = APIRouter(prefix="/api/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    username: str = Field(min_length=2, max_length=50)
    password: str = Field(min_length=6, max_length=100)
    nickname: str = Field(default="", max_length=50)


class LoginRequest(BaseModel):
    username: str
    password: str


class RoleRequest(BaseModel):
    role: str = Field(pattern="^(investor|founder)$")


@router.post("/register")
async def register(req: RegisterRequest):
    existing = await get_user_by_username(req.username)
    if existing:
        raise HTTPException(status_code=400, detail="Username already exists")
    user = await create_user(req.username, req.password, req.nickname)
    if user is None:
        raise HTTPException(status_code=500, detail="Failed to create user")
    token = create_token(user.id)
    return {"token": token, "user": user.to_dict()}


@router.post("/login")
async def login(req: LoginRequest):
    user = await get_user_by_username(req.username)
    if user is None or not User.verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    token = create_token(user.id)
    return {"token": token, "user": user.to_dict()}


@router.post("/role")
async def set_role(req: RoleRequest, user: User = Depends(get_current_user)):
    await update_user_role(user.id, req.role)
    user.role = req.role
    return {"user": user.to_dict()}


@router.get("/me")
async def me(user: User = Depends(get_current_user)):
    return {"user": user.to_dict()}
