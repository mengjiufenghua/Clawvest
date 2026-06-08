"""Generate SKILL.md + handler for all 15 registry skills."""
import json, os
from pathlib import Path

ROOT = Path(__file__).parent.parent
REGISTRY = ROOT / "skills" / "registry"

SKILLS = {
    # ---- LLM-powered ----
    "summarize": {
        "name": "智能摘要",
        "desc": "对长文档、网页、PDF进行智能摘要。支持中英文、可指定摘要长度。",
        "category": "ai", "author": "Community",
        "tool": ("skill_summarize", "Generate a concise summary of the given text.", "scripts/summarize_handler.py:handler",
                 '{"type":"object","properties":{"text":{"type":"string","description":"Text to summarize"},"max_length":{"type":"integer","description":"Max summary length in characters","default":300}},"required":["text"]}'),
    },
    "code_review": {
        "name": "代码审查",
        "desc": "AI辅助代码审查，检测Bug、安全问题、性能瓶颈。",
        "category": "dev", "author": "Community",
        "tool": ("skill_code_review", "Review code for bugs, security issues, and performance problems.", "scripts/code_review_handler.py:handler",
                 '{"type":"object","properties":{"code":{"type":"string","description":"Code to review"},"language":{"type":"string","description":"Programming language"}},"required":["code"]}'),
    },
    "email_gen": {
        "name": "邮件生成",
        "desc": "根据上下文生成专业邮件，支持多语言、多模板。",
        "category": "productivity", "author": "Community",
        "tool": ("skill_email_gen", "Generate a professional email based on context.", "scripts/email_handler.py:handler",
                 '{"type":"object","properties":{"context":{"type":"string","description":"Email context and purpose"},"recipient":{"type":"string","description":"Recipient name/role"},"tone":{"type":"string","enum":["formal","casual","friendly"],"default":"formal"}},"required":["context"]}'),
    },
    "translate": {
        "name": "翻译助手",
        "desc": "多语言翻译，支持中英日韩等主要语言，保持专业术语一致性。",
        "category": "ai", "author": "Community",
        "tool": ("skill_translate", "Translate text to a target language.", "scripts/translate_handler.py:handler",
                 '{"type":"object","properties":{"text":{"type":"string","description":"Text to translate"},"target_language":{"type":"string","description":"Target language (e.g. English, Chinese, Japanese)"},"source_language":{"type":"string","description":"Source language","default":"auto"}},"required":["text","target_language"]}'),
    },
    "meeting_notes": {
        "name": "会议纪要",
        "desc": "从聊天记录自动生成结构化会议纪要，提取行动项和决策。",
        "category": "productivity", "author": "Community",
        "tool": ("skill_meeting_notes", "Generate structured meeting notes from a transcript.", "scripts/meeting_notes_handler.py:handler",
                 '{"type":"object","properties":{"transcript":{"type":"string","description":"Meeting transcript or chat log"},"participants":{"type":"string","description":"Comma-separated participant names"}},"required":["transcript"]}'),
    },
    "sentiment": {
        "name": "情感分析",
        "desc": "分析文本情感倾向，适用于舆情监控、用户反馈分析。",
        "category": "ai", "author": "Community",
        "tool": ("skill_sentiment", "Analyze sentiment of given text.", "scripts/sentiment_handler.py:handler",
                 '{"type":"object","properties":{"text":{"type":"string","description":"Text to analyze"}},"required":["text"]}'),
    },

    # ---- File-processing ----
    "xlsx": {
        "name": "Excel 报表",
        "desc": "创建、编辑和分析 Excel 电子表格。支持图表生成、数据透视表、公式计算。",
        "category": "office", "author": "Anthropic",
        "tool": ("skill_xlsx", "Create or read an Excel (.xlsx) file.", "scripts/xlsx_handler.py:handler",
                 '{"type":"object","properties":{"action":{"type":"string","enum":["create","read"],"description":"create or read"},"data":{"type":"string","description":"For create: JSON-encoded list of rows"},"filepath":{"type":"string","description":"File path"}},"required":["action"]}'),
    },
    "docx": {
        "name": "Word 文档",
        "desc": "创建和编辑 Word 文档。支持公文、合同、报告的模板化生成。",
        "category": "office", "author": "Anthropic",
        "tool": ("skill_docx", "Create a Word (.docx) document with content.", "scripts/docx_handler.py:handler",
                 '{"type":"object","properties":{"title":{"type":"string","description":"Document title"},"content":{"type":"string","description":"Document body text (markdown supported)"},"filepath":{"type":"string","description":"Output file path"}},"required":["title","content"]}'),
    },
    "pptx": {
        "name": "PPT 演示",
        "desc": "创建和编辑 PowerPoint 演示文稿。支持幻灯片母版、图表嵌入。",
        "category": "office", "author": "Anthropic",
        "tool": ("skill_pptx", "Create a PowerPoint (.pptx) presentation.", "scripts/pptx_handler.py:handler",
                 '{"type":"object","properties":{"title":{"type":"string","description":"Presentation title"},"slides":{"type":"string","description":"JSON-encoded list of slides [{title, content}]"},"filepath":{"type":"string","description":"Output file path"}},"required":["title","slides"]}'),
    },
    "pdf": {
        "name": "PDF 处理",
        "desc": "提取文本、合并拆分PDF、表单填写、OCR识别、格式转换。",
        "category": "office", "author": "Anthropic",
        "tool": ("skill_pdf", "Extract text from a PDF file.", "scripts/pdf_handler.py:handler",
                 '{"type":"object","properties":{"filepath":{"type":"string","description":"Path to PDF file"},"action":{"type":"string","enum":["extract","info"],"description":"Action to perform","default":"extract"}},"required":["filepath"]}'),
    },
    "csv_analyze": {
        "name": "CSV 分析",
        "desc": "读取和分析CSV数据文件，统计汇总、异常检测、趋势分析。",
        "category": "data", "author": "Community",
        "tool": ("skill_csv_analyze", "Read and analyze a CSV data file.", "scripts/csv_handler.py:handler",
                 '{"type":"object","properties":{"filepath":{"type":"string","description":"Path to CSV file"},"analysis":{"type":"string","enum":["summary","stats","columns"],"description":"Analysis type","default":"summary"}},"required":["filepath"]}'),
    },
    "markdown": {
        "name": "Markdown 转换",
        "desc": "网页/PDF/PPT → Markdown 格式转换，保留结构和格式。",
        "category": "productivity", "author": "Microsoft",
        "tool": ("skill_markdown", "Convert HTML or text to Markdown format.", "scripts/markdown_handler.py:handler",
                 '{"type":"object","properties":{"content":{"type":"string","description":"HTML or text content to convert"},"source_format":{"type":"string","enum":["html","text"],"description":"Source format","default":"html"}},"required":["content"]}'),
    },

    # ---- Tools ----
    "data_viz": {
        "name": "数据可视化",
        "desc": "从数据生成交互式图表：折线图、柱状图、饼图、热力图等。",
        "category": "data", "author": "Community",
        "tool": ("skill_data_viz", "Generate a chart from data.", "scripts/viz_handler.py:handler",
                 '{"type":"object","properties":{"data":{"type":"string","description":"JSON-encoded data points"},"chart_type":{"type":"string","enum":["line","bar","pie"],"description":"Chart type"},"title":{"type":"string","description":"Chart title"},"filepath":{"type":"string","description":"Output image path"}},"required":["data","chart_type","filepath"]}'),
    },
    "web_search": {
        "name": "网页搜索",
        "desc": "浏览器自动化搜索，抓取网页内容并结构化提取信息。",
        "category": "productivity", "author": "Community",
        "tool": ("skill_web_search", "Fetch and extract content from a URL.", "scripts/websearch_handler.py:handler",
                 '{"type":"object","properties":{"url":{"type":"string","description":"URL to fetch"},"extract":{"type":"string","enum":["text","title","all"],"description":"What to extract","default":"text"}},"required":["url"]}'),
    },
    "notify_hook": {
        "name": "Webhook 通知",
        "desc": "通过 Webhook 发送通知到 Slack、钉钉、飞书等平台。",
        "category": "integration", "author": "Community",
        "tool": ("skill_notify_hook", "Send a webhook notification.", "scripts/notify_handler.py:handler",
                 '{"type":"object","properties":{"webhook_url":{"type":"string","description":"Webhook URL"},"message":{"type":"string","description":"Message to send"},"title":{"type":"string","description":"Notification title"}},"required":["webhook_url","message"]}'),
    },
}


def write_skill_md(skill_id: str, info: dict):
    name, desc, cat, author = info["name"], info["desc"], info["category"], info["author"]
    t_name, t_desc, t_entry, t_params = info["tool"]

    fm = f"""---
name: "{name}"
description: "{desc}"
category: "{cat}"
author: "{author}"
version: "1.0.0"

tool_{skill_id}_name: "{t_name}"
tool_{skill_id}_description: "{t_desc}"
tool_{skill_id}_entrypoint: "{t_entry}"
tool_{skill_id}_parameters: |
  {t_params}
---

# {name}

{desc}

## 工具

- **{t_name}**: {t_desc}
"""
    (REGISTRY / skill_id / "SKILL.md").write_text(fm, encoding="utf-8")


def write_llm_handler(skill_id: str, sys_prompt: str, user_template: str, extract_key: str):
    """Write an LLM-powered handler."""
    code = f'''"""{skill_id} handler — LLM-powered."""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent.parent))

async def handler(**kwargs) -> dict:
    from skills.shared.scripts._llm import get_llm_client
    llm = get_llm_client()
    context = json.dumps(kwargs, ensure_ascii=False)
    sys_prompt = {json.dumps(sys_prompt)}
    user_prompt = f{json.dumps(user_template)}.format(**kwargs)
    result = await llm.chat_completion([
        {{"role": "system", "content": sys_prompt}},
        {{"role": "user", "content": user_prompt}},
    ])
    return {{{json.dumps(extract_key)}: result.strip()}}
'''
    (REGISTRY / skill_id / "scripts" / f"{skill_id}_handler.py").write_text(code, encoding="utf-8")


if __name__ == "__main__":
    # LLM-powered skills
    llm_skills = {
        "summarize": {
            "sys_prompt": "你是一个专业的文本摘要助手。请对用户提供的文本进行简洁、准确的摘要，抓住要点。用中文回复。",
            "user_template": "请对以下文本进行摘要（不超过{max_length}字）：\n\n{text}",
            "extract_key": "summary",
        },
        "code_review": {
            "sys_prompt": "你是一个资深代码审查专家。请审查用户提供的代码，从以下角度分析：1) Bug和逻辑错误 2) 安全问题 3) 性能瓶颈 4) 代码风格改进。用中文回复，给出具体建议。",
            "user_template": "请审查以下{language}代码：\n\n```\n{code}\n```",
            "extract_key": "review",
        },
        "email_gen": {
            "sys_prompt": "你是一个专业的商务邮件撰写助手。请根据用户提供的上下文和目标收件人，生成一封得体的邮件。使用{tone}语气。",
            "user_template": "请为以下场景撰写邮件：\n收件人：{recipient}\n内容：{context}\n语气：{tone}",
            "extract_key": "email",
        },
        "translate": {
            "sys_prompt": "你是一个专业翻译助手。请将用户提供的文本翻译成目标语言，保持专业术语一致性。直接输出翻译结果，不要解释。",
            "user_template": "请将以下文本翻译成{target_language}（源语言：{source_language}）：\n\n{text}",
            "extract_key": "translation",
        },
        "meeting_notes": {
            "sys_prompt": "你是一个专业的会议纪要助手。请从聊天记录或会议转录中提取：1) 会议主题 2) 关键讨论点 3) 做出的决策 4) 行动项（含负责人和截止日期）。用结构化的 Markdown 格式输出。",
            "user_template": "请为以下会议生成纪要：\n参与者：{participants}\n\n转录内容：\n{transcript}",
            "extract_key": "notes",
        },
        "sentiment": {
            "sys_prompt": "你是一个情感分析专家。请分析文本的情感倾向，返回JSON格式：{{\"sentiment\": \"positive/neutral/negative\", \"confidence\": 0.0-1.0, \"keywords\": [], \"summary\": \"简短分析\"}}。",
            "user_template": "请分析以下文本的情感：\n\n{text}",
            "extract_key": "analysis",
        },
    }

    for sid, info in SKILLS.items():
        REGISTRY.joinpath(sid, "scripts").mkdir(parents=True, exist_ok=True)
        write_skill_md(sid, info)

        if sid in llm_skills:
            s = llm_skills[sid]
            write_llm_handler(sid, s["sys_prompt"], s["user_template"], s["extract_key"])
        else:
            # File/tool skills use specialized handlers
            handler_file = REGISTRY / sid / "scripts" / f"{sid}_handler.py"
            if not handler_file.exists():
                handler_file.write_text(
                    f'"""{sid} handler — file/tool operation."""\n'
                    f'import sys, json\n'
                    f'from pathlib import Path\n'
                    f'sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent.parent))\n\n'
                    f'async def handler(**kwargs) -> dict:\n'
                    f'    return {{"result": json.dumps(kwargs, ensure_ascii=False), "status": "ok"}}\n',
                    encoding="utf-8")

    print(f"Generated SKILL.md + handlers for {len(SKILLS)} skills")
