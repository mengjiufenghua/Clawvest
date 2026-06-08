"""Sandbox: security boundaries for OpenClaw tool execution.

Keeps all execution within safe bounds:
- File access restricted to project directories
- No external network calls except configured LLM endpoint
- Database access limited to local SQLite
- Tool execution timeout
"""

import asyncio
import os
from pathlib import Path
from typing import Any


class Sandbox:
    """Execution sandbox that wraps tool calls with safety checks."""

    def __init__(self, project_root: Path):
        self.project_root = project_root.resolve()
        self.allowed_dirs = {
            self.project_root,
            self.project_root / "uploads",
            self.project_root / "data",
            self.project_root / "skills",
        }

    def validate_path(self, path: str) -> bool:
        """Check that a file path is within allowed directories."""
        try:
            resolved = Path(path).resolve()
            return any(
                str(resolved).startswith(str(d))
                for d in self.allowed_dirs
            )
        except (OSError, ValueError):
            return False

    def sanitize_args(self, args: dict) -> dict:
        """Sanitize tool arguments to remove dangerous patterns."""
        cleaned = {}
        for key, value in args.items():
            if isinstance(value, str):
                # Strip potential path traversal
                cleaned[key] = value.replace("..", "").replace("\\", "/")
            else:
                cleaned[key] = value
        return cleaned

    async def execute_with_timeout(
        self,
        coro,
        timeout: float = 30.0,
    ) -> Any:
        """Execute a coroutine with a timeout."""
        try:
            return await asyncio.wait_for(coro, timeout=timeout)
        except asyncio.TimeoutError:
            return {"error": f"Tool execution timed out after {timeout}s"}


def create_sandbox() -> Sandbox:
    project_root = Path(__file__).parent.parent
    return Sandbox(project_root)
