---
name: "邮件生成"
description: "根据上下文生成专业邮件，支持多语言、多模板。"
category: "productivity"
author: "Community"
version: "1.0.0"

tool_email_gen_name: "skill_email_gen"
tool_email_gen_description: "Generate a professional email based on context."
tool_email_gen_entrypoint: "scripts/email_handler.py:handler"
tool_email_gen_parameters: |
  {"type":"object","properties":{"context":{"type":"string","description":"Email context and purpose"},"recipient":{"type":"string","description":"Recipient name/role"},"tone":{"type":"string","enum":["formal","casual","friendly"],"default":"formal"}},"required":["context"]}
---

# 邮件生成

根据上下文生成专业邮件，支持多语言、多模板。

## 工具

- **skill_email_gen**: Generate a professional email based on context.
