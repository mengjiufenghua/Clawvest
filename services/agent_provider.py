"""Universal agent provider — dispatches to OpenClaw, OpenAI-compatible, or custom endpoints."""
import json, sys
from typing import Any

import httpx


def _resolve_llm(llm_id: str = "", llm_base_url: str = "", llm_api_key: str = "", llm_model: str = "") -> dict:
    """Resolve LLM config: registry ID > custom fields > defaults."""
    if llm_id and llm_id != "__custom__":
        from models.llm_registry import get_llm_config
        return get_llm_config(llm_id)
    if llm_base_url:
        return {"base_url": llm_base_url, "api_key": llm_api_key, "model": llm_model}
    from config.settings import settings
    return {"base_url": settings.llm_base_url, "api_key": settings.llm_api_key, "model": settings.llm_model}


async def call_agent(
    provider_type: str,
    provider_config: str,
    messages: list[dict],
    user_id: str = "",
    user_role: str = "",
    tools: list[dict] | None = None,
    llm_id: str = "",
    llm_base_url: str = "",
    llm_api_key: str = "",
    llm_model: str = "",
) -> dict:
    """Dispatch a chat request to the appropriate agent provider."""
    llm = _resolve_llm(llm_id, llm_base_url, llm_api_key, llm_model)

    # OTA: check if agent called switch_llm to override the model
    from skills.registry.llm_router.scripts.llm_router import get_active_llm
    ota_id = get_active_llm(user_id)
    if ota_id:
        ota = _resolve_llm(ota_id)
        if ota["base_url"]:
            llm = ota

    if provider_type == "openclaw" or not provider_type:
        # Use built-in OpenClaw Gateway (with optional custom LLM)
        from openclaw.gateway import get_gateway
        gw = get_gateway()
        orig_url, orig_key, orig_model = gw.base_url, gw.api_key, gw.model
        if llm["base_url"]:
            gw.base_url = llm["base_url"]
        if llm["api_key"]:
            gw.api_key = llm["api_key"]
        if llm["model"]:
            gw.model = llm["model"]
        user_msg = messages[-1]["content"] if messages else ""
        history = messages[1:-1] if len(messages) > 2 else None
        result = await gw.chat(
            user_message=user_msg,
            user_id=user_id,
            user_role=user_role,
            history=history,
        )
        gw.base_url, gw.api_key, gw.model = orig_url, orig_key, orig_model
        return result

    elif provider_type == "hermes":
        # Use local Hermes Agent engine (with optional custom LLM)
        from openclaw.hermes_adapter import HermesProvider
        hp = HermesProvider(
            base_url=llm["base_url"],
            api_key=llm["api_key"],
            model=llm["model"],
        )
        await hp.start()
        user_msg = messages[-1]["content"] if messages else ""
        system = messages[0]["content"] if messages and messages[0]["role"] == "system" else ""
        history = messages[1:-1] if len(messages) > 2 else None
        return await hp.chat(
            user_message=user_msg,
            history=history,
            system_prompt=system,
            user_id=user_id,
            user_role=user_role,
        )

    elif provider_type == "openai_compatible":
        return await _call_openai_compatible(provider_config, messages, tools)

    elif provider_type == "custom":
        return await _call_custom_endpoint(provider_config, messages)

    else:
        return {"text": f"未知的 provider 类型: {provider_type}", "via": "error"}


async def _call_openai_compatible(config_str: str, messages: list[dict], tools: list[dict] | None = None) -> dict:
    """Call an OpenAI-compatible API (Hermes, local LLM, etc.)."""
    try:
        config = json.loads(config_str)
    except json.JSONDecodeError:
        return {"text": "Provider 配置格式错误", "via": "error"}

    endpoint = config.get("endpoint", "").rstrip("/")
    api_key = config.get("api_key", "")
    model = config.get("model", "hermes")

    if not endpoint:
        return {"text": "未配置 endpoint", "via": "error"}

    payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": 0.3,
    }
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"

    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                f"{endpoint}/chat/completions",
                headers=headers,
                json=payload,
            )
            if resp.status_code != 200:
                return {"text": f"外部 Agent 返回错误: {resp.status_code}", "via": "error"}

            data = resp.json()
            content = data["choices"][0]["message"].get("content", "")
            return {"text": content.strip(), "via": "external"}
    except httpx.ConnectError:
        return {"text": "无法连接到外部 Agent，请确认服务已启动", "via": "error"}
    except Exception as e:
        return {"text": f"调用外部 Agent 失败: {str(e)[:200]}", "via": "error"}


async def _call_custom_endpoint(config_str: str, messages: list[dict]) -> dict:
    """Call a custom HTTP endpoint for agent communication."""
    try:
        config = json.loads(config_str)
    except json.JSONDecodeError:
        return {"text": "Provider 配置格式错误", "via": "error"}

    endpoint = config.get("endpoint", "")
    api_key = config.get("api_key", "")

    if not endpoint:
        return {"text": "未配置 endpoint", "via": "error"}

    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                endpoint,
                headers=headers,
                json={"messages": messages},
            )
            if resp.status_code != 200:
                return {"text": f"外部 Agent 返回错误: {resp.status_code}", "via": "error"}
            data = resp.json()
            return {"text": data.get("text", data.get("content", str(data))), "via": "custom"}
    except httpx.ConnectError:
        return {"text": "无法连接到本地 Agent，请确认服务已启动", "via": "error"}
    except Exception as e:
        return {"text": f"调用本地 Agent 失败: {str(e)[:200]}", "via": "error"}
