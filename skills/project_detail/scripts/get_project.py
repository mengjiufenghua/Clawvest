"""Get project detail - CLI + async handler."""

import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from models.project import get_project_by_id, increment_view_count


async def handler(ctx: Any = None, project_id: str = "") -> dict:
    project = await get_project_by_id(project_id)
    if project is None:
        return {"error": "Project not found"}
    await increment_view_count(project_id)
    return {"project": project.to_dict()}
