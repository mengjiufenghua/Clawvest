"""Sentiment analysis handler - 情感分析

Analyzes sentiment of input text and returns sentiment label with confidence score.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent.parent))


async def handler(text: str = "", **kwargs) -> dict:
    """Analyze the sentiment of the input text.

    Args:
        text: The text to analyze for sentiment.

    Returns:
        dict with keys: sentiment (positive/negative/neutral),
                        confidence (0-1 float),
                        reason (brief explanation in Chinese).
    """
    from skills.shared.scripts._llm import get_llm_client

    llm = get_llm_client()

    system_prompt = (
        "你是一个情感分析专家。请分析给定文本的情感倾向。"
        "你必须以严格的JSON格式返回结果，包含以下字段：\n"
        '- sentiment: 情感分类，可选值为 "positive"（积极）、"negative"（消极）、'
        '"neutral"（中性）\n'
        "- confidence: 置信度，0到1之间的浮点数\n"
        "- reason: 简短的判断理由（中文）\n"
        "只返回JSON，不要包含其他内容。"
    )

    user_message = f"请分析以下文本的情感：\n\n{text}"

    result = await llm.extract_json(system_prompt, user_message)

    return {
        "sentiment": result.get("sentiment", "neutral"),
        "confidence": float(result.get("confidence", 0.5)),
        "reason": result.get("reason", ""),
    }
