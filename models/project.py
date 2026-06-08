"""Project model and database queries."""

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from db.connection import get_db


@dataclass
class Project:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    owner_id: str = ""
    name: str = ""
    tagline: str = ""
    industry: str = ""
    region: str = ""
    stage: str = ""
    amount: int = 0
    description: str = ""
    bp_file_path: str | None = None
    bp_summary: str | None = None
    bp_fields_json: str | None = None
    team_info: str = ""
    product_info: str = ""
    market_info: str = ""
    funding_purpose: str = ""
    status: str = "draft"
    view_count: int = 0
    favorite_count: int = 0
    comment_count: int = 0
    created_at: str = ""
    updated_at: str = ""

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "owner_id": self.owner_id,
            "name": self.name,
            "tagline": self.tagline,
            "industry": self.industry,
            "region": self.region,
            "stage": self.stage,
            "amount": self.amount,
            "description": self.description,
            "bp_file_path": self.bp_file_path,
            "bp_summary": self.bp_summary,
            "bp_fields_json": self.bp_fields_json,
            "team_info": self.team_info,
            "product_info": self.product_info,
            "market_info": self.market_info,
            "funding_purpose": self.funding_purpose,
            "status": self.status,
            "view_count": self.view_count,
            "favorite_count": self.favorite_count,
            "comment_count": self.comment_count,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    def card_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "tagline": self.tagline,
            "industry": self.industry,
            "region": self.region,
            "stage": self.stage,
            "amount": self.amount,
            "status": self.status,
            "favorite_count": self.favorite_count,
            "comment_count": self.comment_count,
            "created_at": self.created_at,
        }


async def search_projects(
    industry: str = "",
    region: str = "",
    stage: str = "",
    amount_min: int | None = None,
    amount_max: int | None = None,
    keyword: str = "",
    sort: str = "newest",
    page: int = 1,
    page_size: int = 12,
    user_id: str = "",
) -> tuple[list[dict], int]:
    db = await get_db()
    try:
        conditions = []
        params: list = []
        if not user_id:
            conditions.append("p.status = 'approved'")
        else:
            conditions.append("(p.status = 'approved' OR p.owner_id = ?)")
            params.append(user_id)

        if industry:
            conditions.append("p.industry = ?")
            params.append(industry)
        if region:
            conditions.append("p.region = ?")
            params.append(region)
        if stage:
            conditions.append("p.stage = ?")
            params.append(stage)
        if amount_min is not None:
            conditions.append("p.amount >= ?")
            params.append(amount_min)
        if amount_max is not None:
            conditions.append("p.amount <= ?")
            params.append(amount_max)

        where_clause = " AND ".join(conditions)

        if keyword:
            like_clause = " AND (p.name LIKE ? OR p.tagline LIKE ? OR p.description LIKE ?)"
            like_param = f"%{keyword}%"
            where_clause += like_clause
            params.extend([like_param, like_param, like_param])

        count_sql = f"SELECT COUNT(*) FROM projects p WHERE {where_clause}"
        items_sql = f"""
            SELECT p.* FROM projects p
            WHERE {where_clause}
            ORDER BY {'p.created_at DESC' if sort == 'newest' else 'p.favorite_count DESC'}
            LIMIT ? OFFSET ?
        """

        async with db.execute(count_sql, tuple(params)) as cur:
            row = await cur.fetchone()
            total = row[0] if row else 0

        params.extend([page_size, (page - 1) * page_size])
        async with db.execute(items_sql, tuple(params)) as cur:
            rows = await cur.fetchall()

        projects = []
        for row in rows:
            p = Project(**dict(row))
            projects.append(p.card_dict())

        return projects, total
    finally:
        await db.close()


async def get_project_by_id(project_id: str) -> Project | None:
    db = await get_db()
    try:
        async with db.execute("SELECT * FROM projects WHERE id = ?", (project_id,)) as cur:
            row = await cur.fetchone()
            if row:
                return Project(**dict(row))
    finally:
        await db.close()
    return None


async def create_project(owner_id: str, **fields) -> Project | None:
    db = await get_db()
    try:
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        project_id = str(uuid.uuid4())
        await db.execute(
            """INSERT INTO projects (id, owner_id, name, tagline, industry, region, stage, amount,
               description, team_info, product_info, market_info, funding_purpose,
               status, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'draft', ?, ?)""",
            (
                project_id, owner_id,
                fields.get("name", ""), fields.get("tagline", ""),
                fields.get("industry", ""), fields.get("region", ""),
                fields.get("stage", ""), fields.get("amount", 0),
                fields.get("description", ""), fields.get("team_info", ""),
                fields.get("product_info", ""), fields.get("market_info", ""),
                fields.get("funding_purpose", ""), now, now,
            ),
        )
        await db.commit()
        return await get_project_by_id(project_id)
    except Exception:
        await db.rollback()
        return None
    finally:
        await db.close()


async def update_project(project_id: str, **fields) -> Project | None:
    db = await get_db()
    try:
        allowed = [
            "name", "tagline", "industry", "region", "stage", "amount",
            "description", "team_info", "product_info", "market_info",
            "funding_purpose", "bp_file_path", "bp_summary", "bp_fields_json",
        ]
        set_parts = []
        params = []
        for key in allowed:
            if key in fields:
                set_parts.append(f"{key} = ?")
                params.append(fields[key])
        if not set_parts:
            return await get_project_by_id(project_id)
        params.append(project_id)
        sql = f"UPDATE projects SET {', '.join(set_parts)} WHERE id = ?"
        await db.execute(sql, tuple(params))
        await db.commit()
        return await get_project_by_id(project_id)
    except Exception:
        await db.rollback()
        return None
    finally:
        await db.close()


async def update_project_status(project_id: str, status: str) -> bool:
    db = await get_db()
    try:
        await db.execute(
            "UPDATE projects SET status = ?, updated_at = datetime('now') WHERE id = ?",
            (status, project_id),
        )
        await db.commit()
        return True
    except Exception:
        return False
    finally:
        await db.close()


async def increment_view_count(project_id: str) -> None:
    db = await get_db()
    try:
        await db.execute(
            "UPDATE projects SET view_count = view_count + 1 WHERE id = ?",
            (project_id,),
        )
        await db.commit()
    finally:
        await db.close()


async def list_projects_by_owner(owner_id: str) -> list[dict]:
    db = await get_db()
    try:
        async with db.execute(
            "SELECT * FROM projects WHERE owner_id = ? ORDER BY created_at DESC",
            (owner_id,),
        ) as cur:
            rows = await cur.fetchall()
        return [Project(**dict(row)).card_dict() for row in rows]
    finally:
        await db.close()
