"""Hermes Agent provider — wraps Nous Research Hermes as a local agent engine.

Usage:
    from openclaw.hermes_adapter import HermesProvider
    provider = HermesProvider()
    await provider.start()
    result = await provider.chat("hello")
"""

import sys, os, asyncio, concurrent.futures
from pathlib import Path
from typing import Any

HERMES_ROOT = Path(__file__).parent / "hermes_agent"
if str(HERMES_ROOT) not in sys.path:
    sys.path.insert(0, str(HERMES_ROOT))


class HermesProvider:
    """Local Hermes Agent provider."""

    verbose: bool = False

    def __init__(
        self,
        base_url: str = "",
        api_key: str = "",
        model: str = "",
    ):
        self.base_url = base_url or os.getenv("LLM_BASE_URL", "https://api.deepseek.com/v1")
        self.api_key = api_key or os.getenv("LLM_API_KEY", "")
        self.model = model or os.getenv("LLM_MODEL", "deepseek-v4-flash")
        self._agent = None
        self._started = False

    async def start(self) -> None:
        """Initialize the Hermes agent."""
        if self._started:
            return

        # Set env vars Hermes needs
        os.environ.setdefault("OPENAI_COMPATIBLE_API_KEY", self.api_key)

        # Suppress Hermes verbose output when not in debug mode
        null = open(os.devnull, "w")
        ctx = __import__("contextlib")
        with ctx.redirect_stdout(null if not self.verbose else sys.__stdout__), \
             ctx.redirect_stderr(null if not self.verbose else sys.__stderr__):
            from run_agent import AIAgent
            self._agent = AIAgent(
                base_url=self.base_url,
                api_key=self.api_key,
                model=self.model,
                provider="openai_compatible",
                api_mode="chat_completions",
                max_iterations=20,
            )
        self._started = True

    async def chat(
        self,
        user_message: str,
        history: list[dict] | None = None,
        system_prompt: str = "",
        user_id: str = "",
        user_role: str = "",
    ) -> dict:
        """Send a message to Hermes and get a response.

        Runs Hermes' sync chat() in a thread pool to avoid asyncio nesting issues.
        """
        if not self._started:
            await self.start()

        # Build full message
        full_message = user_message
        if system_prompt or history:
            ctx_parts = []
            if system_prompt:
                ctx_parts.append(f"[系统指令]\n{system_prompt}")
            if history:
                ctx_lines = [f"{m['role']}: {m['content'][:500]}" for m in history[-6:]]
                ctx_parts.append("[对话历史]\n" + "\n".join(ctx_lines))
            ctx_parts.append(f"[当前消息]\n{user_message}")
            full_message = "\n\n".join(ctx_parts)

        # Run Hermes' sync chat() in thread pool with output suppressed
        def _chat():
            null = open(os.devnull, "w")
            ctx = __import__("contextlib")
            with ctx.redirect_stdout(null if not self.verbose else sys.__stdout__), \
                 ctx.redirect_stderr(null if not self.verbose else sys.__stderr__):
                return self._agent.chat(full_message)

        loop = asyncio.get_event_loop()
        try:
            result = await loop.run_in_executor(None, _chat)
            return {"text": result.strip() if result else "", "via": "hermes"}
        except Exception as e:
            import traceback
            traceback.print_exc()
            return {"text": f"Hermes 调用失败: {str(e)[:200]}", "via": "hermes-error"}

    async def close(self) -> None:
        """Shutdown the Hermes agent."""
        if self._agent:
            try:
                await self._agent.close()
            except Exception:
                pass
            self._agent = None
            self._started = False


# Singleton
_hermes_provider: HermesProvider | None = None


def get_hermes_provider(
    base_url: str = "",
    api_key: str = "",
    model: str = "",
) -> HermesProvider:
    global _hermes_provider
    if _hermes_provider is None:
        from config.settings import settings
        _hermes_provider = HermesProvider(
            base_url=base_url or settings.llm_base_url,
            api_key=api_key or settings.llm_api_key,
            model=model or settings.llm_model,
        )
    return _hermes_provider
