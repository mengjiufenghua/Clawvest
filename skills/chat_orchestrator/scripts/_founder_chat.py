"""Founder chat handler: state machine for project submission."""

import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from models.chat_session import update_session_context
from models.project import create_project

STATES = ["IDLE", "AWAITING_BP", "PARSING", "COLLECTING", "CONFIRMING", "SUBMITTED"]
REQUIRED_FIELDS = ["name", "tagline", "industry", "region", "stage", "amount"]

FIELD_QUESTIONS = {
    "name": "项目名称是什么？",
    "tagline": "一句话介绍（30字以内）？",
    "industry": "所属行业？(ai / hard_tech / healthcare / consumer / enterprise / education / fintech / other)",
    "region": "所在城市？(shenzhen / beijing / shanghai / hangzhou / guangzhou / chengdu / other)",
    "stage": "当前融资轮次？(angel / pre_a / a / b / c_plus)",
    "amount": "融资金额（万人民币）？",
    "description": "项目简介（2-3句话）？",
    "team_info": "请介绍一下团队背景？",
    "product_info": "请介绍一下产品或服务？",
    "market_info": "市场分析是怎样的？",
    "funding_purpose": "融资金额将如何使用？",
}


async def handle_founder_message(
    session: Any,
    message: str,
    user_id: str,
    has_attachment: bool = False,
    attachment_info: dict | None = None,
    channel: str = "web",
) -> dict:
    context = session.get_context()
    state = context.get("state", "IDLE")
    collected = context.get("collected_fields", {})

    # State transitions
    if state == "IDLE":
        if has_attachment and attachment_info:
            state = "PARSING"
        elif any(kw in message for kw in ["提交", "上传", "bp", "商业计划"]):
            state = "AWAITING_BP"
        else:
            return {
                "response_type": "text",
                "text": "我是小投虾助手！您可以通过以下方式提交项目：\n1️⃣ 直接上传BP文件（PDF格式）\n2️⃣ 回复「提交项目」开始对话式填写\n\n📌 也可以随时问我审核状态。",
            }

    if state == "AWAITING_BP":
        if has_attachment and attachment_info:
            state = "PARSING"
        else:
            return {
                "response_type": "text",
                "text": "请上传您的商业计划书（PDF格式，不超过50MB）。",
            }

    if state == "PARSING":
        if attachment_info:
            fields = attachment_info.get("fields", {})
            collected.update(fields)
        state = "COLLECTING"

    if state == "COLLECTING":
        if not has_attachment:
            from skills.chat_orchestrator.scripts._entity_extractor import extract_entities
            parsed = await extract_entities(message, collected)
            if parsed:
                collected.update(parsed)

        missing = [f for f in REQUIRED_FIELDS if not collected.get(f)]
        if not missing:
            state = "CONFIRMING"
        else:
            questions = "\n".join([f"「{f}」{FIELD_QUESTIONS.get(f, '')}" for f in missing[:3]])
            collected_list = "\n".join([
                f"✅ {f}: {collected[f]}" for f in REQUIRED_FIELDS if collected.get(f)
            ])
            await update_session_context(session.id, {
                "state": state,
                "collected_fields": collected,
            })
            return {
                "response_type": "form_prompt",
                "text": f"📋 已收集到的信息：\n{collected_list or '（暂无）'}\n\n📝 还需要补充：\n{questions}",
                "collected_fields": collected,
                "missing_fields": missing,
            }

    if state == "CONFIRMING":
        if any(kw in message for kw in ["提交", "确认", "yes", "ok", "好"]):
            project = await create_project(user_id, **collected)
            if project:
                state = "SUBMITTED"
                await update_session_context(session.id, {
                    "state": state,
                    "collected_fields": collected,
                    "project_id": project.id,
                })
                return {
                    "response_type": "text",
                    "text": "项目已提交审核，我们将在1-3个工作日内完成审核。您可以随时问「查看审核状态」。",
                    "project_id": project.id,
                }
            return {"response_type": "text", "text": "提交失败，请稍后重试。"}
        else:
            summary = "\n".join([
                f"{FIELD_QUESTIONS.get(k, k)} {collected.get(k, '')}"
                for k in REQUIRED_FIELDS
            ])
            return {
                "response_type": "text",
                "text": f"请确认以下信息无误：\n\n{summary}\n\n回复「提交」确认发布项目。",
            }

    # Save context and return
    await update_session_context(session.id, {
        "state": state,
        "collected_fields": collected,
    })

    if state == "AWAITING_BP":
        return {"response_type": "text", "text": "请上传您的商业计划书（PDF格式，不超过50MB）。"}

    return {"response_type": "text", "text": "请继续..."}
