"""Project API routes."""

from fastapi import APIRouter, Depends, HTTPException, Query

from auth.middleware import get_current_user
from models.project import (
    Project,
    create_project,
    get_project_by_id,
    increment_view_count,
    list_projects_by_owner,
    search_projects,
    update_project,
    update_project_status,
)
from models.user import User

router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.get("")
async def list_projects(
    industry: str = Query(default=""),
    region: str = Query(default=""),
    stage: str = Query(default=""),
    amount_min: int | None = Query(default=None),
    amount_max: int | None = Query(default=None),
    keyword: str = Query(default=""),
    sort: str = Query(default="newest"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=48),
    user_id: str = Query(default=""),
):
    items, total = await search_projects(
        industry=industry, region=region, stage=stage,
        amount_min=amount_min, amount_max=amount_max,
        keyword=keyword, sort=sort, page=page, page_size=page_size,
        user_id=user_id,
    )
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.get("/mine")
async def my_projects(user: User = Depends(get_current_user)):
    items = await list_projects_by_owner(user.id)
    return {"items": items}


@router.get("/{project_id}")
async def get_project(project_id: str):
    project = await get_project_by_id(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    await increment_view_count(project_id)
    return {"project": project.to_dict()}


@router.post("")
async def create_project_route(
    body: dict,
    user: User = Depends(get_current_user),
):
    project = await create_project(user.id, **body)
    if project is None:
        raise HTTPException(status_code=500, detail="Failed to create project")
    return {"project": project.to_dict()}


@router.put("/{project_id}")
async def update_project_route(
    project_id: str,
    body: dict,
    user: User = Depends(get_current_user),
):
    project = await get_project_by_id(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    if project.owner_id != user.id:
        raise HTTPException(status_code=403, detail="Not your project")
    updated = await update_project(project_id, **body)
    if updated is None:
        raise HTTPException(status_code=500, detail="Failed to update project")
    return {"project": updated.to_dict()}


@router.put("/{project_id}/submit")
async def submit_project(project_id: str, user: User = Depends(get_current_user)):
    project = await get_project_by_id(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    if project.owner_id != user.id:
        raise HTTPException(status_code=403, detail="Not your project")
    if project.status != "draft":
        raise HTTPException(status_code=400, detail="Project is not in draft status")
    await update_project_status(project_id, "pending")
    return {"status": "pending"}


@router.get("/{project_id}/bp-url")
async def get_bp_url(project_id: str, user: User = Depends(get_current_user)):
    project = await get_project_by_id(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    if not project.bp_file_path:
        raise HTTPException(status_code=404, detail="No BP file uploaded")
    return {"url": f"/api/files/{project.id}"}
