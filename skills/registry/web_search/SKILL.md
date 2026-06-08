---
name: "网页搜索"
description: "搜索网页或抓取URL内容。支持关键词搜索和指定URL抓取。"
category: "productivity"
author: "Community"
version: "1.0.0"

tool_web_search_name: "skill_web_search"
tool_web_search_description: "Search the web by query keyword OR fetch content from a specific URL. Use query for searching (weather, news, info) or url for fetching a known page."
tool_web_search_entrypoint: "scripts/web_search_handler.py:handler"
tool_web_search_parameters: |
  {"type":"object","properties":{"query":{"type":"string","description":"Search query, e.g. 'Beijing weather today'"},"url":{"type":"string","description":"Specific URL to fetch (alternative to query)"},"extract":{"type":"string","enum":["text","title","all"],"default":"text"}},"required":[]}
---
