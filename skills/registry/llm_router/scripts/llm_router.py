"""LLM Router handler — agent-controlled model switching.

Agents can call switch_llm() to pick the best model for each task.
Simple tasks → fast/cheap model, complex tasks → powerful model.
"""

import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent.parent))

# Global store: {user_id: llm_id}
_active_overrides: dict[str, str] = {}


def set_active_llm(user_id: str, llm_id: str):
    """Set an active LLM override for a user."""
    _active_overrides[user_id] = llm_id


def get_active_llm(user_id: str) -> str:
    """Get the active LLM override for a user (empty = none)."""
    return _active_overrides.get(user_id, "")


def clear_active_llm(user_id: str):
    """Clear the override."""
    _active_overrides.pop(user_id, None)


async def handler(reason: str = "", llm_id: str = "", **kwargs) -> dict:
    """Switch the LLM backend or list available APIs.

    Args:
        reason: Why switching (for logging)
        llm_id: API ID to switch to, or empty to list available
    """
    from models.llm_registry import REGISTRY

    if not llm_id:
        # List available APIs
        apis = []
        for r in REGISTRY:
            apis.append({
                "id": r["id"],
                "name": r["name"],
                "icon": r["icon"],
                "models": r["models"],
                "default": r.get("default_model", r["models"][0] if r["models"] else ""),
            })
        return {
            "status": "ok",
            "available_apis": apis,
            "hint": "Choose an API by id and call switch_llm again with llm_id set.",
        }

    # Validate
    valid = [r["id"] for r in REGISTRY]
    if llm_id not in valid:
        return {"status": "error", "message": f"Unknown LLM API: {llm_id}. Available: {', '.join(valid)}"}

    # Store the override (user_id is passed by the runtime context)
    user_id = kwargs.get("user_id", "")
    if user_id:
        set_active_llm(user_id, llm_id)

    # Find the API info
    info = next((r for r in REGISTRY if r["id"] == llm_id), None)
    name = info["name"] if info else llm_id

    return {
        "status": "ok",
        "switched_to": llm_id,
        "name": name,
        "reason": reason,
        "message": f"已切换到 {name}({llm_id})。原因: {reason or 'agent自主决策'}",
    }
