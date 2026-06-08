"""Meeting notes handler - 会议纪要

Generates structured meeting notes from transcripts with action items and decisions.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent.parent))


async def handler(
    transcript: str = "",
    participants: str = "",
    **kwargs,
) -> dict:
    """Generate structured meeting notes from a transcript.

    Args:
        transcript: The meeting transcript or notes to process.
        participants: Comma-separated list of participants.

    Returns:
        dict with key "meeting_notes" containing the structured notes.
    """
    from skills.shared.scripts._llm import get_llm_client

    llm = get_llm_client()

    participants_info = f"\n参与人员：{participants}" if participants else ""

    system_prompt = (
        "你是一个专业的会议纪要整理助手。请根据会议记录生成结构化的会议纪要。"
        "纪要应包含：会议概要、主要议题、重要决策、行动项（含责任人和截止日期）、下次会议安排。"
        "使用中文输出，格式清晰易读。"
    )

    user_message = (
        f"请为以下会议记录生成结构化的会议纪要：\n"
        f"{participants_info}\n"
        f"会议记录：\n{transcript}\n\n"
        f"请按以下结构组织纪要：\n"
        f"1. 会议概要（时间、地点、参会人员）\n"
        f"2. 主要议题与讨论要点\n"
        f"3. 重要决策\n"
        f"4. 行动项（责任人 + 截止日期）\n"
        f"5. 下次会议安排"
    )

    notes = await llm.chat_completion(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ]
    )

    return {"meeting_notes": notes.strip()}
