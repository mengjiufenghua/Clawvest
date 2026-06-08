"""Email generation handler - 邮件生成

Generates professional emails with configurable tone based on provided context.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent.parent))


async def handler(
    context: str = "",
    recipient: str = "",
    subject: str = "",
    tone: str = "formal",
    **kwargs,
) -> dict:
    """Generate a professional email based on provided context.

    Args:
        context: The email content and context (required).
        recipient: Name of the email recipient.
        subject: Email subject line.
        tone: Tone style - "formal", "casual", or "friendly".

    Returns:
        dict with key "email" containing the generated email text.
    """
    from skills.shared.scripts._llm import get_llm_client

    llm = get_llm_client()

    tone_map = {
        "formal": "正式专业",
        "casual": "轻松随意",
        "friendly": "亲切友好",
    }
    tone_desc = tone_map.get(tone, "正式专业")

    system_prompt = (
        f"你是一个专业的商务邮件撰写助手。请根据用户提供的信息，"
        f"生成一封{tone_desc}的邮件。邮件应包含合适的称呼、正文和署名。"
    )

    user_message = "请生成一封邮件：\n"
    if recipient:
        user_message += f"- 收件人：{recipient}\n"
    if subject:
        user_message += f"- 主题：{subject}\n"
    user_message += f"- 内容要点：{context}\n"
    user_message += f"- 语气：{tone_desc}\n"

    email_text = await llm.chat_completion(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ]
    )

    return {"email": email_text.strip()}
