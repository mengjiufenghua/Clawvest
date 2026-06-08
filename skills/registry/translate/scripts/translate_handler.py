"""Translation handler - 翻译助手

Translates text between languages with automatic source language detection.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent.parent))


async def handler(
    text: str = "",
    target_language: str = "",
    source_language: str = "auto",
    **kwargs,
) -> dict:
    """Translate text to the target language.

    Args:
        text: The text to translate.
        target_language: Target language name (e.g. "英文", "中文", "日文").
        source_language: Source language, "auto" for automatic detection.

    Returns:
        dict with keys: translated_text, target_language, source_language.
    """
    from skills.shared.scripts._llm import get_llm_client

    llm = get_llm_client()

    source_hint = (
        f"（源语言：{source_language}）"
        if source_language != "auto"
        else "（请自动检测源语言）"
    )

    system_prompt = (
        f"你是一个专业的翻译助手。请将用户提供的文本翻译成{target_language}。"
        f"保持原文的语义、风格和格式。只输出翻译结果，不要添加额外说明。"
    )

    user_message = (
        f"请将以下文本翻译成{target_language}{source_hint}：\n\n{text}"
    )

    translated = await llm.chat_completion(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ]
    )

    return {
        "translated_text": translated.strip(),
        "target_language": target_language,
        "source_language": source_language,
    }
