---
name: "CSV 分析"
description: "读取和分析CSV数据文件，统计汇总、异常检测、趋势分析。"
category: "data"
author: "Community"
version: "1.0.0"

tool_csv_analyze_name: "skill_csv_analyze"
tool_csv_analyze_description: "Read and analyze a CSV data file."
tool_csv_analyze_entrypoint: "scripts/csv_handler.py:handler"
tool_csv_analyze_parameters: |
  {"type":"object","properties":{"filepath":{"type":"string","description":"Path to CSV file"},"analysis":{"type":"string","enum":["summary","stats","columns"],"description":"Analysis type","default":"summary"}},"required":["filepath"]}
---

# CSV 分析

读取和分析CSV数据文件，统计汇总、异常检测、趋势分析。

## 工具

- **skill_csv_analyze**: Read and analyze a CSV data file.
