---
name: "PPT 演示"
description: "创建和编辑 PowerPoint 演示文稿。支持幻灯片母版、图表嵌入。"
category: "office"
author: "Anthropic"
version: "1.0.0"

tool_pptx_name: "skill_pptx"
tool_pptx_description: "Create a PowerPoint (.pptx) presentation."
tool_pptx_entrypoint: "scripts/pptx_handler.py:handler"
tool_pptx_parameters: |
  {"type":"object","properties":{"title":{"type":"string","description":"Presentation title"},"slides":{"type":"string","description":"JSON-encoded list of slides [{title, content}]"},"filepath":{"type":"string","description":"Output file path"}},"required":["title","slides"]}
---

# PPT 演示

创建和编辑 PowerPoint 演示文稿。支持幻灯片母版、图表嵌入。

## 工具

- **skill_pptx**: Create a PowerPoint (.pptx) presentation.
