---
name: "LLM 路由"
description: "根据任务复杂度自动选择最合适的 LLM API，简单任务用快速模型，复杂推理用强力模型"
category: "ai"
author: "Clawvest"
version: "1.0.0"
scope: "all"

tool_switch_name: "switch_llm"
tool_switch_description: "Switch the LLM backend to a different model. Call this when the current task would benefit from a different model's capabilities. For simple questions use fast models, for complex reasoning or code use powerful models."
tool_switch_entrypoint: "scripts/llm_router.py:handler"
tool_switch_parameters: |
  {"type":"object","properties":{"reason":{"type":"string","description":"Why you are switching models"},"llm_id":{"type":"string","description":"LLM API ID to switch to (leave empty to list available)"}},"required":[]}
---
