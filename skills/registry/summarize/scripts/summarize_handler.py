"""Summarize handler - 智能摘要

Generates a concise summary of input text using LLM.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent.parent))


async def handler(text: str = "", max_length: int = 200, **kwargs) -> dict:
    """Generate a summary of the input text.

    Args:
        text: The text to summarize.
        max_length: Maximum word count for the summary.

    Returns:
        dict with key "summary" containing the summarized text.
    """
    from skills.shared.scripts._llm import get_llm_client

    llm = get_llm_client()

    system_prompt = (
        "你是一个专业的文本摘要助手。请对用户提供的文本进行简洁、准确的摘要，"
        "提取核心要点，保留关键信息。"
    )
    user_message = f"请对以下文本进行摘要，摘要不超过{max_length}字：\n\n{text}"

    summary = await llm.chat_completion(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ]
    )

    return {"summary": summary.strip()}
