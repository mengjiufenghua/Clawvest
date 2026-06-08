---
name: "Excel 报表"
description: "创建、编辑和分析 Excel 电子表格。支持图表生成、数据透视表、公式计算。"
category: "office"
author: "Anthropic"
version: "1.0.0"

tool_xlsx_name: "skill_xlsx"
tool_xlsx_description: "Create or read an Excel (.xlsx) file."
tool_xlsx_entrypoint: "scripts/xlsx_handler.py:handler"
tool_xlsx_parameters: |
  {"type":"object","properties":{"action":{"type":"string","enum":["create","read"],"description":"create or read"},"data":{"type":"string","description":"For create: JSON-encoded list of rows"},"filepath":{"type":"string","description":"File path"}},"required":["action"]}
---

# Excel 报表

创建、编辑和分析 Excel 电子表格。支持图表生成、数据透视表、公式计算。

## 工具

- **skill_xlsx**: Create or read an Excel (.xlsx) file.
