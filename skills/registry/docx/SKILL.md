---
name: "Word 文档"
description: "创建和编辑 Word 文档。支持公文、合同、报告的模板化生成。"
category: "office"
author: "Anthropic"
version: "1.0.0"

tool_docx_name: "skill_docx"
tool_docx_description: "Create a Word (.docx) document with content."
tool_docx_entrypoint: "scripts/docx_handler.py:handler"
tool_docx_parameters: |
  {"type":"object","properties":{"title":{"type":"string","description":"Document title"},"content":{"type":"string","description":"Document body text (markdown supported)"},"filepath":{"type":"string","description":"Output file path"}},"required":["title","content"]}
---

# Word 文档

创建和编辑 Word 文档。支持公文、合同、报告的模板化生成。

## 工具

- **skill_docx**: Create a Word (.docx) document with content.
