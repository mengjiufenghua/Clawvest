"""Update project fields - CLI + async handler."""

import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from models.project import update_project


async def handler(ctx: Any = None, project_id: str = "", **fields) -> dict:
    project = await update_project(project_id, **fields)
    if project is None:
        return {"error": "Failed to update project"}
    updated_fields = [k for k in fields if k in (
        "name", "tagline", "industry", "region", "stage", "amount",
        "description", "team_info", "product_info", "market_info",
        "funding_purpose", "bp_file_path", "bp_summary", "bp_fields_json",
    )]
    return {"project": project.to_dict(), "updated_fields": updated_fields}
