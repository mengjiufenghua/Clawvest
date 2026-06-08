---
name: "会议纪要"
description: "从聊天记录自动生成结构化会议纪要，提取行动项和决策。"
category: "productivity"
author: "Community"
version: "1.0.0"

tool_meeting_notes_name: "skill_meeting_notes"
tool_meeting_notes_description: "Generate structured meeting notes from a transcript."
tool_meeting_notes_entrypoint: "scripts/meeting_notes_handler.py:handler"
tool_meeting_notes_parameters: |
  {"type":"object","properties":{"transcript":{"type":"string","description":"Meeting transcript or chat log"},"participants":{"type":"string","description":"Comma-separated participant names"}},"required":["transcript"]}
---

# 会议纪要

从聊天记录自动生成结构化会议纪要，提取行动项和决策。

## 工具

- **skill_meeting_notes**: Generate structured meeting notes from a transcript.
