"""OpenClaw Gateway: LLM-driven tool orchestration with function calling.

Replaces keyword-based intent routing. The LLM receives a system prompt
describing the platform + all available tools, and autonomously decides
which skills to invoke based on user messages.
"""

import json
import sys
from pathlib import Path
from typing import Any

import httpx

from config.settings import settings
from openclaw.loader import load_skills, tools_to_openai, ToolDef
from openclaw.runtime import execute_tool, RunContext, SkillDeps
from openclaw.sandbox import create_sandbox


SYSTEM_PROMPT = """你是"小投虾"平台的AI助手，用🦞作为标识。

你可以通过 function calling 调用工具完成任务。用户安装了哪些工具你就用哪些。
遇到超出知识范围的问题时，主动调用工具而不是拒绝。
用中文回复，简洁有帮助。"""


class OpenClawGateway:
    """Local OpenClaw-compatible gateway for clawvest."""

    verbose: bool = False

    def __init__(self):
        self.skills_root = Path(__file__).parent.parent / "skills"
        self.skills = load_skills(self.skills_root)
        self.tools: list[ToolDef] = []
        for skill in self.skills:
            self.tools.extend(skill.tools)
        self.openai_tools = tools_to_openai(self.tools)
        self.sandbox = create_sandbox()
        self.base_url = settings.llm_base_url.rstrip("/")
        self.api_key = settings.llm_api_key
        self.model = settings.llm_model

    def _log(self, msg: str):
        if self.verbose:
            print(msg, file=sys.stderr)

    def get_skill_summary(self) -> str:
        lines = []
        for skill in self.skills:
            tool_names = [t.name for t in skill.tools]
            lines.append(f"- **{skill.name}**: {skill.description} (工具: {', '.join(tool_names)})")
        return "\n".join(lines)

    async def chat(
        self,
        user_message: str,
        user_id: str = "",
        user_role: str = "",
        history: list[dict] | None = None,
        extra_tools: list[dict] | None = None,
        extra_tool_handlers: dict | None = None,
    ) -> dict:
        """Process a user message through the OpenClaw pipeline."""

        tools = list(self.openai_tools)
        handlers = {}
        if extra_tools:
            tools.extend(extra_tools)
        if extra_tool_handlers:
            handlers.update(extra_tool_handlers)
        
        messages: list[dict] = [
            {"role": "system", "content": self._build_system_prompt(user_role)},
        ]

        if history:
            messages.extend(history[-20:])  # Last 20 messages for context

        messages.append({"role": "user", "content": user_message})

        # LLM loop: allow up to 3 turns, then force text
        max_turns = 3
        for turn in range(max_turns):
            tk_list = tools if turn == 0 else None  # Only send tools on first call
            response = await self._call_llm(messages, tk_list)

            choice = response["choices"][0]
            finish_reason = choice.get("finish_reason", "stop")
            has_tool_calls = bool(choice.get("message", {}).get("tool_calls"))
            
            if has_tool_calls:
                # LLM wants to call a tool
                tool_calls = choice["message"].get("tool_calls", [])
                if not tool_calls:
                    break

                # Add assistant message with tool calls
                messages.append(choice["message"])

                # Execute each tool call
                for tc in tool_calls:
                    func_name = tc["function"]["name"]
                    func_args = json.loads(tc["function"]["arguments"])
                    func_args = self.sandbox.sanitize_args(func_args)

                    result = await self._execute_tool(func_name, func_args, user_id, user_role, extra_tool_handlers or {})

                    # Format result for LLM readability — truncate long text fields
                    formatted = {}
                    for k, v in result.items():
                        if isinstance(v, str) and len(v) > 2000:
                            formatted[k] = v[:2000] + f"\n... (truncated, {len(v)} chars total)"
                        elif isinstance(v, list) and len(v) > 5:
                            formatted[k] = v[:5]
                            if k == "results":
                                formatted["hint"] = "Summarize the key information from these search results for the user."
                        else:
                            formatted[k] = v

                    messages.append({
                        "role": "tool",
                        "tool_call_id": tc["id"],
                        "content": json.dumps(formatted, ensure_ascii=False),
                    })
            else:
                # LLM gave a text response — check if it contains inline tool_calls (DeepSeek quirk)
                content = choice["message"].get("content", "")
                import re as _gw_re

                # Extract inline <tool_calls> XML blocks (DeepSeek often writes these in content)
                tc_match = _gw_re.search(r'<tool_calls>\s*(.*?)\s*</tool_calls>', content or '', _gw_re.DOTALL)
                if tc_match and turn < max_turns - 1:
                    tc_text = tc_match.group(1)
                    # Parse inline tool calls: <invoke name="x"><parameter name="y">val</parameter></invoke>
                    invokes = _gw_re.findall(r'<invoke\s+name="([^"]+)"\s*>(.*?)</invoke>', tc_text, _gw_re.DOTALL)
                    if invokes and turn == 0:
                        # Execute the inline tools
                        messages.append(choice["message"])  # keep assistant message
                        for func_name, params_text in invokes[:3]:
                            params = {}
                            for p in _gw_re.findall(r'<parameter\s+name="([^"]+)"[^>]*>(.*?)</parameter>', params_text, _gw_re.DOTALL):
                                params[p[0]] = p[1].strip()
                            if not params:
                                try:
                                    params = json.loads(params_text.strip())
                                except Exception:
                                    params = {}
                            params = self.sandbox.sanitize_args(params)
                            result = await self._execute_tool(func_name, params, user_id, user_role, extra_tool_handlers or {})
                            formatted = {}
                            for k, v in result.items():
                                if isinstance(v, str) and len(v) > 2000:
                                    formatted[k] = v[:2000] + f"\n... ({len(v)} chars)"
                                elif isinstance(v, list) and len(v) > 5:
                                    formatted[k] = v[:5]
                                else:
                                    formatted[k] = v
                            messages.append({
                                "role": "tool",
                                "tool_call_id": f"inline_{func_name}",
                                "content": json.dumps(formatted, ensure_ascii=False),
                            })
                        continue  # go to next turn with tool results

                # Clean content for final response
                content = _gw_re.sub(r'<tool_calls>.*?</tool_calls>', '', content or '', flags=_gw_re.DOTALL)
                content = _gw_re.sub(r'<\s*/\s*tool_calls\s*>', '', content or '')
                # If LLM responded with just an apology and we have tool results, ask it to synthesize
                if any(m["role"] == "tool" for m in messages) and len(content.strip()) < 30:
                    messages.append({"role": "user", "content": "请根据上面工具返回的结果，用中文简洁地回答用户最初的问题。直接给出答案，不要道歉。"})
                    try:
                        resp2 = await self._call_llm(messages, None)
                        content = resp2["choices"][0]["message"].get("content", "")
                    except Exception:
                        pass
                return {
                    "response_type": "text",
                    "text": content.strip(),
                    "via": "openclaw",
                }

        return {
            "response_type": "text",
            "text": "抱歉，处理您的请求时遇到了一些问题，请稍后重试。",
            "via": "openclaw",
        }

    def _build_system_prompt(self, user_role: str) -> str:
        role_note = ""
        if user_role == "investor":
            role_note = "\n当前用户是**投资人**身份。可以帮ta搜索项目、查看详情。"
        elif user_role == "founder":
            role_note = "\n当前用户是**项目方**身份。可以帮ta提交项目、上传BP、查看审核状态。"

        return SYSTEM_PROMPT + role_note

    async def _call_llm(self, messages: list[dict], tools: list[dict] | None = None) -> dict:
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.3,
        }
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"

        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )
            if resp.status_code != 200:
                self._log(f"[OpenClaw LLM ERROR] {resp.status_code}: {resp.text[:500]}")
                resp.raise_for_status()
            return resp.json()

    async def _execute_tool(
        self,
        tool_name: str,
        arguments: dict,
        user_id: str,
        user_role: str,
        extra_handlers: dict = None,
    ) -> dict:
        if extra_handlers is None:
            extra_handlers = {}
        # Check extra handlers first
        if tool_name in extra_handlers:
            try:
                result = await extra_handlers[tool_name](**arguments)
                return result
            except Exception as e:
                return {"error": str(e)}
        tool = next((t for t in self.tools if t.name == tool_name), None)
        if tool is None:
            return {"error": f"Unknown tool: {tool_name}"}

        return await execute_tool(
            tool_name=tool.name,
            entrypoint=tool.entrypoint,
            arguments=arguments,
            user_id=user_id,
            user_role=user_role,
            skills_root=str(self.skills_root),
        )


# Singleton
_gateway: OpenClawGateway | None = None


def get_gateway() -> OpenClawGateway:
    global _gateway
    if _gateway is None:
        _gateway = OpenClawGateway()
    return _gateway
