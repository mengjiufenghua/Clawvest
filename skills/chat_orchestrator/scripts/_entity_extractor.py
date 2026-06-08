"""LLM-based entity extraction from natural language messages."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from skills.shared.scripts._llm import get_llm_client

ENTITY_SYSTEM_PROMPT = """You are a search filter extractor for an investment project platform. Extract structured filters from the user's natural language message.

Return a JSON object with ONLY fields you can extract. Empty string/0 if not found.

Fields:
- industry: ai | hard_tech | healthcare | consumer | enterprise | education | fintech | other
- region: shenzhen | beijing | shanghai | hangzhou | guangzhou | chengdu | other
- stage: angel | pre_a | a | b | c_plus
- amount_min: minimum funding amount in 万 RMB (integer)
- amount_max: maximum funding amount in 万 RMB (integer)
- keyword: free-text keyword for project name/description search
- reset: true ONLY if user explicitly says to clear/restart search (重新搜索, 重来, 清除, reset)

Mapping rules:
- "天使轮" or "种子轮" -> stage: angel
- "A轮" -> stage: a
- "Pre-A" or "PreA" -> stage: pre_a
- "B轮" -> stage: b
- "硬科技" or "硬件" -> industry: hard_tech
- "AI" or "人工智能" -> industry: ai
- "医疗" or "健康" -> industry: healthcare
- "教育" or "培训" -> industry: education
- "消费" or "零售" -> industry: consumer
- "企业" or "SaaS" -> industry: enterprise
- "金融" or "fintech" -> industry: fintech
- "500万以内" -> amount_max: 500
- "100万到500万" -> amount_min: 100, amount_max: 500
- Any natural language money amounts in 万 RMB"""


async def extract_entities(message: str, existing_filters: dict | None = None) -> dict:
    llm = get_llm_client()

    context_note = ""
    if existing_filters:
        context_note = f"\nCurrent active filters: {existing_filters}\n"
        context_note += "Merge new filters with existing ones. New values override old for the same field."

    user_message = f"User message: {message}{context_note}"

    try:
        entities = await llm.extract_json(
            system_prompt=ENTITY_SYSTEM_PROMPT,
            user_message=user_message,
            temperature=0.1,
        )
    except Exception:
        return {}

    if entities.get("reset"):
        return {"reset": True}

    if existing_filters:
        for key, value in entities.items():
            if value:
                existing_filters[key] = value
        return existing_filters

    return entities
