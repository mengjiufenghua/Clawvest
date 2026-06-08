"""Feishu webhook handler: signature verification and message parsing."""

import hashlib
import hmac
import json
from datetime import datetime, timezone

from config.settings import settings


def verify_signature(timestamp: str, nonce: str, body: str, signature: str) -> bool:
    """Verify Feishu webhook HMAC-SHA256 signature."""
    raw = f"{timestamp}{nonce}{settings.feishu_verification_token}{body}"
    expected = hmac.new(
        settings.feishu_verification_token.encode(),
        raw.encode(),
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


def parse_event(body: dict) -> dict | None:
    """Parse Feishu event body, extract message text and user info."""
    event_type = body.get("header", {}).get("event_type", "")
    event = body.get("event", {})

    if event_type == "im.message.receive_v1":
        message = event.get("message", {})
        content_str = message.get("content", "{}")
        try:
            content = json.loads(content_str)
        except json.JSONDecodeError:
            content = {}

        return {
            "event_type": "message",
            "chat_id": message.get("chat_id", ""),
            "message_id": message.get("message_id", ""),
            "user_id": event.get("sender", {}).get("sender_id", {}).get("open_id", ""),
            "text": content.get("text", ""),
            "message_type": message.get("message_type", "text"),
        }

    if event_type == "im.message.receive_v1" and "file" in str(body):
        return {
            "event_type": "file",
            "chat_id": event.get("message", {}).get("chat_id", ""),
            "user_id": event.get("sender", {}).get("sender_id", {}).get("open_id", ""),
        }

    return None
