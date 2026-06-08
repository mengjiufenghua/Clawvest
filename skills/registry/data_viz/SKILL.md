---
name: "数据可视化"
description: "从数据生成交互式图表：折线图、柱状图、饼图、热力图等。"
category: "data"
author: "Community"
version: "1.0.0"

tool_data_viz_name: "skill_data_viz"
tool_data_viz_description: "Generate a chart from data."
tool_data_viz_entrypoint: "scripts/viz_handler.py:handler"
tool_data_viz_parameters: |
  {"type":"object","properties":{"data":{"type":"string","description":"JSON-encoded data points"},"chart_type":{"type":"string","enum":["line","bar","pie"],"description":"Chart type"},"title":{"type":"string","description":"Chart title"},"filepath":{"type":"string","description":"Output image path"}},"required":["data","chart_type","filepath"]}
---

# 数据可视化

从数据生成交互式图表：折线图、柱状图、饼图、热力图等。

## 工具

- **skill_data_viz**: Generate a chart from data.
