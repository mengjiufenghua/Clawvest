"""notify_hook handler."""
import sys, json, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent.parent))

DATA_DIR = Path(__file__).parent.parent.parent.parent.parent / "data" / "generated"
DATA_DIR.mkdir(parents=True, exist_ok=True)


async def handler(webhook_url: str = "", message: str = "", title: str = "", **kwargs) -> dict:
    import httpx
    payload = {}
    if "slack" in webhook_url:
        payload = {"text": f"*{title}*\n{message}"} if title else {"text": message}
    elif "dingtalk" in webhook_url or "ding" in webhook_url:
        payload = {"msgtype": "text", "text": {"content": f"[{title}] {message}" if title else message}}
    elif "feishu" in webhook_url:
        payload = {"msg_type": "text", "content": {"text": f"{title}\n{message}" if title else message}}
    else:
        payload = {"text": f"**{title}**\n{message}" if title else message}
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(webhook_url, json=payload)
            return {"status": "ok" if resp.status_code < 400 else "failed", "http_status": resp.status_code}
    except Exception as e:
        return {"error": str(e)}
