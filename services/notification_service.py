"""Notification service: create and dispatch notifications."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from models.notification import create_notification
from api.ws_routes import notification_manager


async def send_notification(
    user_id: str,
    type: str,
    title: str,
    content: str = "",
    link_url: str | None = None,
) -> dict | None:
    notification = await create_notification(user_id, type, title, content, link_url)
    if notification is None:
        return None

    payload = {
        "type": "notification",
        "id": notification.id,
        "notification_type": notification.type,
        "title": notification.title,
        "content": notification.content,
        "link_url": notification.link_url,
        "created_at": notification.created_at,
    }
    await notification_manager.broadcast_to_user(user_id, payload)
    return payload
