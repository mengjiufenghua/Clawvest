---
name: "bp-parse"
description: "Parse uploaded BP PDF using LLM to extract structured project metadata."
category: "provider:clawvest"
provider_type: "clawvest"
instance_required: "false"

triggers:
  - 上传BP
  - 解析BP
  - 解析商业计划书
  - upload BP
  - parse business plan

tool_parse_name: "clawvest_parse_bp"
tool_parse_description: "Extract text from PDF and use LLM to parse structured project fields."
tool_parse_entrypoint: "scripts/parse_bp.py:handler"
tool_parse_parameters: |
  {"type":"object","properties":{"file_path":{"type":"string","description":"Local path to uploaded PDF"},"existing_fields":{"type":"object","description":"Already-filled fields"}},"required":["file_path"]}
---
