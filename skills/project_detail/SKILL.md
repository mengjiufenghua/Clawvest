---
name: "project-detail"
description: "Get full project details including team, product, market, funding info."
category: "provider:clawvest"
provider_type: "clawvest"
instance_required: "false"

triggers:
  - 查看项目
  - 项目详情
  - project detail

use_when:
  - User wants to view one specific project in depth
  - User clicks a project card in the gallery or chat

avoid_when:
  - User wants to browse multiple projects (use project-search)

tool_get_name: "clawvest_get_project"
tool_get_description: "Retrieve full project detail by ID."
tool_get_entrypoint: "scripts/get_project.py:handler"
tool_get_parameters: |
  {"type":"object","properties":{"project_id":{"type":"string"}},"required":["project_id"]}
---
