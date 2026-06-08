---
name: "project-submit"
description: "Create, update, and submit projects for review. Trigger when founder wants to create or modify their project."
category: "provider:clawvest"
provider_type: "clawvest"
instance_required: "false"

triggers:
  - 提交项目
  - 发布项目
  - 修改项目
  - create project
  - submit project

use_when:
  - Founder wants to create a new project
  - Founder wants to update existing project fields
  - Founder wants to submit project for review
  - Founder wants to check project review status

tool_create_name: "clawvest_create_project"
tool_create_description: "Create a new project in draft status."
tool_create_entrypoint: "scripts/create_project.py:handler"

tool_update_name: "clawvest_update_project"
tool_update_description: "Update project fields."
tool_update_entrypoint: "scripts/update_project.py:handler"

tool_status_name: "clawvest_project_status"
tool_status_description: "List owner's projects with review status."
tool_status_entrypoint: "scripts/get_project_status.py:handler"
---
