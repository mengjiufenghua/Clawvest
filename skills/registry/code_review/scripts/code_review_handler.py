"""Code review handler - 代码审查

Reviews code for quality, bugs, security, performance, and maintainability.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent.parent))


async def handler(code: str = "", language: str = "", **kwargs) -> dict:
    """Review code and return structured analysis.

    Args:
        code: Source code to review.
        language: Programming language (auto-detected if not provided).

    Returns:
        dict with key "review" containing the review analysis text.
    """
    from skills.shared.scripts._llm import get_llm_client

    llm = get_llm_client()

    lang_hint = f"（编程语言：{language}）" if language else "（请自动检测编程语言）"

    system_prompt = (
        "你是一个资深代码审查专家。请对代码进行全面审查，重点关注："
        "代码质量、潜在Bug、安全漏洞、性能问题、可维护性。"
        "使用中文输出审查结果，给出具体可行的改进建议。"
    )

    user_message = (
        f"请审查以下代码{lang_hint}：\n\n"
        f"```\n{code}\n```\n\n"
        f"请从以下维度进行审查：\n"
        f"1. 代码质量与规范性\n"
        f"2. 潜在Bug与逻辑错误\n"
        f"3. 安全漏洞\n"
        f"4. 性能优化建议\n"
        f"5. 可维护性建议"
    )

    review = await llm.chat_completion(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ]
    )

    return {"review": review.strip()}
