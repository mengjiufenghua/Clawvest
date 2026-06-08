---
name: "智能摘要"
description: "对长文档、网页、PDF进行智能摘要。支持中英文、可指定摘要长度。"
category: "ai"
author: "Community"
version: "1.0.0"

tool_summarize_name: "skill_summarize"
tool_summarize_description: "Generate a concise summary of the given text."
tool_summarize_entrypoint: "scripts/summarize_handler.py:handler"
tool_summarize_parameters: |
  {"type":"object","properties":{"text":{"type":"string","description":"Text to summarize"},"max_length":{"type":"integer","description":"Max summary length in characters","default":300}},"required":["text"]}
---

# 智能摘要

对长文档、网页、PDF进行智能摘要。支持中英文、可指定摘要长度。

## 工具

- **skill_summarize**: Generate a concise summary of the given text.
