"""Runtime: RunContext, SkillDeps, dynamic handler execution.

Provides the execution environment for skill scripts. Handlers receive
a RunContext[SkillDeps] with configuration and can be dynamically imported
from their entrypoint path.
"""

import importlib.util
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Generic, TypeVar

from config.settings import settings


@dataclass
class SkillDeps:
    """Dependencies injected into skill handler context."""
    extra: dict = field(default_factory=dict)
    user_id: str = ""
    user_role: str = ""


T = TypeVar("T")


@dataclass
class RunContext(Generic[T]):
    """Execution context passed to skill handlers (OpenClaw-compatible)."""
    deps: T

    def __init__(self, deps: T):
        self.deps = deps


def _build_deps(user_id: str = "", user_role: str = "") -> SkillDeps:
    return SkillDeps(
        extra={
            "provider_type": "clawvest",
            "provider_instance_name": "default",
            "provider_instances": {
                "clawvest": {
                    "default": {
                        "database_path": settings.database_path,
                        "upload_dir": settings.upload_dir,
                        "llm_base_url": settings.llm_base_url,
                        "llm_model": settings.llm_model,
                    }
                }
            },
        },
        user_id=user_id,
        user_role=user_role,
    )


async def execute_tool(
    tool_name: str,
    entrypoint: str,
    arguments: dict,
    user_id: str = "",
    user_role: str = "",
    skills_root: str = "",
) -> dict:
    """Dynamically import and execute a tool handler."""

    # Resolve the entrypoint path
    # Format: "scripts/foo.py:handler" or "scripts/foo.py"
    if ":" in entrypoint:
        script_rel, func_name = entrypoint.split(":", 1)
    else:
        script_rel = entrypoint
        func_name = "handler"

    project_root = Path(__file__).parent.parent
    skills_dir = Path(skills_root) if skills_root else (project_root / "skills")

    # script_rel is like "scripts/search_projects.py"
    # It lives under skills/<skill_name>/scripts/<file>
    full_path = skills_dir / script_rel  # try direct first

    if not full_path.exists():
        # Search through all skill directories (including registry/ subdirs) for the script
        script_name = Path(script_rel).name
        search_dirs = [skills_dir]
        if (skills_dir / "registry").exists():
            search_dirs.extend((skills_dir / "registry").iterdir())
        for base in search_dirs:
            if base.is_dir() and not base.name.startswith("_"):
                candidate = base / "scripts" / script_name
                if candidate.exists():
                    full_path = candidate
                    break

    if not full_path.exists():
        return {"error": f"Handler not found: {entrypoint}"}

    # Dynamic import
    module_name = f"_tool_{tool_name}"
    spec = importlib.util.spec_from_file_location(module_name, str(full_path))
    if spec is None or spec.loader is None:
        return {"error": f"Cannot load module: {entrypoint}"}

    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)

    handler = getattr(module, func_name, None)
    if handler is None:
        return {"error": f"Handler function '{func_name}' not found in {entrypoint}"}

    # Build RunContext
    deps = _build_deps(user_id, user_role)
    ctx = RunContext(deps)

    # Call the handler
    try:
        if hasattr(handler, "__code__") and "ctx" in handler.__code__.co_varnames[:3]:
            result = await handler(ctx, **arguments)
        else:
            # Handler without ctx parameter
            result = await handler(**arguments)
        return result if isinstance(result, dict) else {"result": result}
    except Exception as e:
        return {"error": str(e)}
