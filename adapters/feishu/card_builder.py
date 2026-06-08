"""Feishu card template builder for structured messages."""

import json


def build_project_card(project: dict) -> dict:
    return {
        "config": {"wide_screen_mode": True},
        "header": {
            "title": {"tag": "plain_text", "content": project.get("name", "")},
            "template": "orange",
        },
        "elements": [
            {"tag": "div", "text": {"tag": "lark_md", "content": project.get("tagline", "")}},
            {"tag": "hr"},
            {
                "tag": "column_set",
                "flex_mode": "bisect",
                "background_style": "default",
                "columns": [
                    {
                        "tag": "column",
                        "width": "weighted",
                        "weight": 1,
                        "elements": [
                            {"tag": "div", "text": {"tag": "lark_md", "content": f"**行业**: {project.get('industry', '')}"}},
                            {"tag": "div", "text": {"tag": "lark_md", "content": f"**地区**: {project.get('region', '')}"}},
                        ],
                    },
                    {
                        "tag": "column",
                        "width": "weighted",
                        "weight": 1,
                        "elements": [
                            {"tag": "div", "text": {"tag": "lark_md", "content": f"**轮次**: {project.get('stage', '')}"}},
                            {"tag": "div", "text": {"tag": "lark_md", "content": f"**金额**: {project.get('amount', 0)}万"}},
                        ],
                    },
                ],
            },
        ],
    }


def build_text_card(text: str) -> dict:
    return {
        "config": {"wide_screen_mode": True},
        "elements": [
            {"tag": "markdown", "content": text},
        ],
    }
