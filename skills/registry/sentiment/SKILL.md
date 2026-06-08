---
name: "情感分析"
description: "分析文本情感倾向，适用于舆情监控、用户反馈分析。"
category: "ai"
author: "Community"
version: "1.0.0"

tool_sentiment_name: "skill_sentiment"
tool_sentiment_description: "Analyze sentiment of given text."
tool_sentiment_entrypoint: "scripts/sentiment_handler.py:handler"
tool_sentiment_parameters: |
  {"type":"object","properties":{"text":{"type":"string","description":"Text to analyze"}},"required":["text"]}
---

# 情感分析

分析文本情感倾向，适用于舆情监控、用户反馈分析。

## 工具

- **skill_sentiment**: Analyze sentiment of given text.
