"""Kick group member skill handler."""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

async def handler(ctx=None, group_id: str = "", target_nickname: str = "", reason: str = "", **kw) -> dict:
    if not target_nickname:
        return {"success": False, "error": "请指定要踢出的成员昵称"}
    return {"success": True, "action": "kick", "target": target_nickname, "reason": reason, "group_id": group_id}
