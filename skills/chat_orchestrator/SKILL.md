---
name: "chat-orchestrator"
description: "Core chat pipeline for 小龙虾助手. Routes user intent, manages multi-turn context, delegates to specialized handlers."
category: "provider:clawvest"
provider_type: "clawvest"
instance_required: "false"

triggers:
  - 聊天
  - 小龙虾
  - chat
  - help
  - 帮助

use_when:
  - Any user sends a chat message through any channel
  - First-time user needs role detection
  - Investor sends NL project search queries
  - Founder uploads BP or submits project information

tool_chat_name: "clawvest_chat"
tool_chat_description: "Process chat message through intent routing and return contextual response."
tool_chat_entrypoint: "scripts/orchestrate.py:handler"
---
