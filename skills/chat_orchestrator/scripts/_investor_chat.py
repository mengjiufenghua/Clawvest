"""Investor chat handler: NL search with multi-turn context."""

import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from models.chat_session import update_session_context
from models.project import search_projects
from skills.chat_orchestrator.scripts._entity_extractor import extract_entities


async def handle_investor_message(
    session: Any,
    message: str,
    channel: str = "web",
) -> dict:
    existing_context = session.get_context()
    existing_filters = existing_context.get("filters", {})

    entities = await extract_entities(message, existing_filters)

    if entities.get("reset"):
        entities = {}
        existing_filters = {}

    filters = {k: v for k, v in entities.items() if k not in ("reset",)}
    filters.pop("reset", None)

    items, total = await search_projects(
        industry=filters.get("industry", ""),
        region=filters.get("region", ""),
        stage=filters.get("stage", ""),
        amount_min=filters.get("amount_min"),
        amount_max=filters.get("amount_max"),
        keyword=filters.get("keyword", ""),
        sort="newest",
        page=1,
        page_size=12,
    )

    # Build filter summary
    filter_labels = []
    if filters.get("region"):
        filter_labels.append(filters["region"])
    if filters.get("industry"):
        filter_labels.append(filters["industry"])
    if filters.get("stage"):
        filter_labels.append(filters["stage"])
    if filters.get("amount_min") or filters.get("amount_max"):
        min_a = filters.get("amount_min", "")
        max_a = filters.get("amount_max", "")
        if min_a and max_a:
            filter_labels.append(f"{min_a}-{max_a}万")
        elif max_a:
            filter_labels.append(f"{max_a}万以内")
        elif min_a:
            filter_labels.append(f"{min_a}万以上")

    filter_summary = "、".join(filter_labels) if filter_labels else "全部"

    if total == 0:
        response_text = f"当前筛选条件：{filter_summary}\n未找到匹配的项目，建议扩大筛选范围。"
        response_type = "text"
        cards = []
    else:
        response_text = f"为您找到 {total} 个{filter_summary}项目"
        if total > 3:
            response_text += f"\n以下是前3个结果，还有 {total - 3} 个匹配项目，可以在项目广场查看全部。"
        response_type = "project_cards"
        cards = items[:3]

    # Save context
    await update_session_context(session.id, {
        "intent": "investor_search",
        "filters": filters,
        "last_result_count": total,
    })

    if channel == "feishu":
        return format_feishu_response(response_text, cards)
    else:
        return {
            "response_type": response_type,
            "text": response_text,
            "cards": cards,
            "filters": filters,
            "total": total,
        }


def format_feishu_response(text: str, cards: list) -> dict:
    return {
        "response_type": "text",
        "text": text,
    }
