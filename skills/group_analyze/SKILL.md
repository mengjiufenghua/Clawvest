---
name: "group-analyze"
description: "分析群内@的用户。读取其个人资料、项目、空间文件并生成分析报告。"
category: "provider:clawvest"
provider_type: "clawvest"
instance_required: "false"

triggers:
  - 分析
  - 看看
  - 了解
  - 分析一下
  - analyze

tool_analyze_name: "clawvest_group_analyze"
tool_analyze_description: "获取指定用户的完整信息：个人资料、项目列表、空间文件。"
tool_analyze_entrypoint: "scripts/analyze_user.py:handler"
tool_analyze_parameters: |
  {"type":"object","properties":{"target_nickname":{"type":"string","description":"要分析的用户昵称"}},"required":["target_nickname"]}
---
