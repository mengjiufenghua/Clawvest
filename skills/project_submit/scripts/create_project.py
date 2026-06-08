"""Create project - CLI + async handler."""

import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from models.project import create_project


async def handler(ctx: Any = None, owner_id: str = "", **fields) -> dict:
    project = await create_project(owner_id, **fields)
    if project is None:
        return {"error": "Failed to create project"}
    return {"project": project.to_dict()}
