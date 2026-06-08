"""Comments API routes."""

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from auth.middleware import get_current_user
from models.comment import create_comment, list_comments
from models.project import get_project_by_id
from models.user import User

router = APIRouter(tags=["comments"])


class CommentRequest(BaseModel):
    content: str = Field(min_length=1, max_length=2000)
    rating: int = Field(default=0, ge=0, le=5)


@router.post("/api/projects/{project_id}/comments")
async def add_comment(project_id: str, req: CommentRequest, user: User = Depends(get_current_user)):
    project = await get_project_by_id(project_id)
    if project is None:
        raise HTTPException(404, detail="Project not found")
    comment = await create_comment(user.id, project_id, req.content, req.rating)
    if comment is None:
        raise HTTPException(429, detail="请勿重复提交")
    return {"comment": comment.__dict__}


@router.get("/api/projects/{project_id}/comments")
async def get_comments(
    project_id: str,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
):
    items, total = await list_comments(project_id, page, page_size)
    return {"items": items, "total": total, "page": page, "page_size": page_size}
