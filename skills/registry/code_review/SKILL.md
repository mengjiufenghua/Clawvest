---
name: "代码审查"
description: "AI辅助代码审查，检测Bug、安全问题、性能瓶颈。"
category: "dev"
author: "Community"
version: "1.0.0"

tool_code_review_name: "skill_code_review"
tool_code_review_description: "Review code for bugs, security issues, and performance problems."
tool_code_review_entrypoint: "scripts/code_review_handler.py:handler"
tool_code_review_parameters: |
  {"type":"object","properties":{"code":{"type":"string","description":"Code to review"},"language":{"type":"string","description":"Programming language"}},"required":["code"]}
---

# 代码审查

AI辅助代码审查，检测Bug、安全问题、性能瓶颈。

## 工具

- **skill_code_review**: Review code for bugs, security issues, and performance problems.
