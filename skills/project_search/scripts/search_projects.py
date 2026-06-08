"""Search projects with filters - CLI + async handler."""

import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from models.project import search_projects


async def handler(ctx: Any = None, **filters) -> dict:
    items, total = await search_projects(
        industry=filters.get("industry", ""),
        region=filters.get("region", ""),
        stage=filters.get("stage", ""),
        amount_min=filters.get("amount_min"),
        amount_max=filters.get("amount_max"),
        keyword=filters.get("keyword", ""),
        sort=filters.get("sort", "newest"),
        page=filters.get("page", 1),
        page_size=filters.get("page_size", 12),
    )
    return {
        "items": items,
        "total": total,
        "page": filters.get("page", 1),
        "page_size": filters.get("page_size", 12),
    }
