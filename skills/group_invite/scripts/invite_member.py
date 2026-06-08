"""Invite member skill handler."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

async def handler(ctx=None, group_id: str = "", target_nickname: str = "", **kw) -> dict:
    if not target_nickname:
        return {"success": False, "error": "请指定要邀请的用户昵称"}
    return {"success": True, "action": "invite", "target": target_nickname, "group_id": group_id}
