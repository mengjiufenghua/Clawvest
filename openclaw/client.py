"""OpenClaw Gateway HTTP client — calls the real OpenClaw Docker container.

OpenClaw exposes an OpenAI-compatible /v1/chat/completions endpoint.
We send chat messages with clawvest skill context and receive tool-augmented responses.
"""

import json
import sys
from typing import Any

import httpx

from config.settings import settings


REQUIRED_PACKAGES = ["httpx"]


class OpenClawClient:
    """HTTP client for OpenClaw Gateway running in Docker sandbox."""

    def __init__(self):
        self.base_url = settings.openclaw_base_url.rstrip("/")
        self.token = settings.openclaw_gateway_token
        self.enabled = settings.openclaw_enabled

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }

    async def chat_completion(
        self,
        messages: list[dict],
        temperature: float = 0.3,
    ) -> str:
        """Send messages to OpenClaw's OpenAI-compatible endpoint."""
        if not self.enabled:
            raise RuntimeError("OpenClaw is not enabled")

        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(
                f"{self.base_url}/v1/chat/completions",
                headers=self._headers(),
                json={
                    "model": "clawvest",  # triggers clawvest agent
                    "messages": messages,
                    "temperature": temperature,
                    "stream": False,
                },
            )
            if resp.status_code != 200:
                print(f"[OpenClaw ERROR] {resp.status_code}: {resp.text[:500]}", file=sys.stderr)
                resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]

    async def health_check(self) -> bool:
        """Check if OpenClaw gateway is reachable (1s timeout)."""
        try:
            async with httpx.AsyncClient(timeout=1.0) as client:
                resp = await client.get(f"{self.base_url}/health")
                return resp.status_code == 200
        except Exception:
            return False


# Singleton
_client: OpenClawClient | None = None


def get_openclaw_client() -> OpenClawClient:
    global _client
    if _client is None:
        _client = OpenClawClient()
    return _client
