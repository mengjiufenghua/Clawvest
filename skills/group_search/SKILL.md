---
name: "group-search"
description: "在平台内搜索项目、用户或文件。当群成员需要查找信息时触发。"
category: "provider:clawvest"
provider_type: "clawvest"
instance_required: "false"

triggers:
  - 搜索
  - 查找
  - 帮我找
  - search
  - 找一下

tool_search_name: "clawvest_group_search"
tool_search_description: "在平台内搜索项目（按行业/地区/轮次/金额）或用户。"
tool_search_entrypoint: "scripts/search_group.py:handler"
tool_search_parameters: |
  {"type":"object","properties":{"keyword":{"type":"string","description":"搜索关键词"},"search_type":{"type":"string","enum":["project","user","file"],"description":"搜索类型"}},"required":["keyword"]}
---

