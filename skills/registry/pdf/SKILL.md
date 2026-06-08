---
name: "PDF 处理"
description: "提取文本、合并拆分PDF、表单填写、OCR识别、格式转换。"
category: "office"
author: "Anthropic"
version: "1.0.0"

tool_pdf_name: "skill_pdf"
tool_pdf_description: "Extract text from a PDF file."
tool_pdf_entrypoint: "scripts/pdf_handler.py:handler"
tool_pdf_parameters: |
  {"type":"object","properties":{"filepath":{"type":"string","description":"Path to PDF file"},"action":{"type":"string","enum":["extract","info"],"description":"Action to perform","default":"extract"}},"required":["filepath"]}
---

# PDF 处理

提取文本、合并拆分PDF、表单填写、OCR识别、格式转换。

## 工具

- **skill_pdf**: Extract text from a PDF file.
