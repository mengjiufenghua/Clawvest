"""Get project status list for owner - CLI + async handler."""

import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from models.project import list_projects_by_owner


async def handler(ctx: Any = None, owner_id: str = "") -> dict:
    projects = await list_projects_by_owner(owner_id)
    return {"projects": projects, "count": len(projects)}
