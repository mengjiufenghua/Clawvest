---
name: "翻译助手"
description: "多语言翻译，支持中英日韩等主要语言，保持专业术语一致性。"
category: "ai"
author: "Community"
version: "1.0.0"

tool_translate_name: "skill_translate"
tool_translate_description: "Translate text to a target language."
tool_translate_entrypoint: "scripts/translate_handler.py:handler"
tool_translate_parameters: |
  {"type":"object","properties":{"text":{"type":"string","description":"Text to translate"},"target_language":{"type":"string","description":"Target language (e.g. English, Chinese, Japanese)"},"source_language":{"type":"string","description":"Source language","default":"auto"}},"required":["text","target_language"]}
---

# 翻译助手

多语言翻译，支持中英日韩等主要语言，保持专业术语一致性。

## 工具

- **skill_translate**: Translate text to a target language.
