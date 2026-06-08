---
name: "project-search"
description: "Search and filter approved projects by industry, region, stage, amount range, keyword."
category: "provider:clawvest"
provider_type: "clawvest"
instance_required: "false"

triggers:
  - 找项目
  - 筛选项目
  - 搜索项目
  - search projects
  - find projects

use_when:
  - User wants to browse or search the project gallery
  - User wants to filter by industry, region, stage, or funding amount
  - User wants keyword search on project name or description

avoid_when:
  - User wants one specific project detail (use project-detail)
  - User wants to submit a project (use project-submit)

tool_search_name: "clawvest_search_projects"
tool_search_description: "Search projects with structured filters and keyword search."
tool_search_entrypoint: "scripts/search_projects.py:handler"
tool_search_parameters: |
  {"type":"object","properties":{"industry":{"type":"string"},"region":{"type":"string"},"stage":{"type":"string"},"amount_min":{"type":"integer"},"amount_max":{"type":"integer"},"keyword":{"type":"string"},"sort":{"type":"string","enum":["newest","popular"]},"page":{"type":"integer","default":1},"page_size":{"type":"integer","default":12}}}
---
"""
