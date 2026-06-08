---
name: "Webhook 通知"
description: "通过 Webhook 发送通知到 Slack、钉钉、飞书等平台。"
category: "integration"
author: "Community"
version: "1.0.0"

tool_notify_hook_name: "skill_notify_hook"
tool_notify_hook_description: "Send a webhook notification."
tool_notify_hook_entrypoint: "scripts/notify_handler.py:handler"
tool_notify_hook_parameters: |
  {"type":"object","properties":{"webhook_url":{"type":"string","description":"Webhook URL"},"message":{"type":"string","description":"Message to send"},"title":{"type":"string","description":"Notification title"}},"required":["webhook_url","message"]}
---

# Webhook 通知

通过 Webhook 发送通知到 Slack、钉钉、飞书等平台。

## 工具

- **skill_notify_hook**: Send a webhook notification.
