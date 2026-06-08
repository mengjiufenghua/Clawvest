"""Skill registry model — catalog + installed skills."""
import uuid, json, os
from pathlib import Path
from db.connection import get_db

SKILLS_DIR = Path(__file__).parent.parent / "skills" / "registry"
SKILLS_DIR.mkdir(parents=True, exist_ok=True)

# Curated catalog of safe, verified skills
CATALOG = [
    # scope: "all" = both agent types, "personal" = personal agent only, "group" = group agent only
    {"id": "xlsx", "name": "Excel 报表", "description": "创建、编辑和分析 Excel 电子表格。", "category": "office", "author": "Anthropic", "version": "1.0.0", "icon": "📊", "scope": "all"},
    {"id": "pdf", "name": "PDF 处理", "description": "提取文本、合并拆分PDF、表单填写、OCR识别。", "category": "office", "author": "Anthropic", "version": "1.0.0", "icon": "📄", "scope": "all"},
    {"id": "docx", "name": "Word 文档", "description": "创建和编辑 Word 文档，支持公文、合同、报告的模板化生成。", "category": "office", "author": "Anthropic", "version": "1.0.0", "icon": "📝", "scope": "all"},
    {"id": "pptx", "name": "PPT 演示", "description": "创建和编辑 PowerPoint 演示文稿。", "category": "office", "author": "Anthropic", "version": "1.0.0", "icon": "📽️", "scope": "all"},
    {"id": "summarize", "name": "智能摘要", "description": "对长文档、网页、PDF进行智能摘要。", "category": "ai", "author": "Community", "version": "1.0.0", "icon": "📋", "scope": "all"},
    {"id": "markdown", "name": "Markdown 转换", "description": "网页/PDF/PPT → Markdown 格式转换。", "category": "productivity", "author": "Microsoft", "version": "1.0.0", "icon": "📑", "scope": "all"},
    {"id": "code_review", "name": "代码审查", "description": "AI辅助代码审查，检测Bug、安全问题、性能瓶颈。", "category": "dev", "author": "Community", "version": "1.0.0", "icon": "🔍", "scope": "personal"},
    {"id": "data_viz", "name": "数据可视化", "description": "从数据生成图表：折线图、柱状图、饼图等。", "category": "data", "author": "Community", "version": "1.0.0", "icon": "📈", "scope": "all"},
    {"id": "web_search", "name": "网页搜索", "description": "抓取网页内容并结构化提取信息。", "category": "productivity", "author": "Community", "version": "1.0.0", "icon": "🌐", "scope": "all"},
    {"id": "email_gen", "name": "邮件生成", "description": "根据上下文生成专业邮件，支持多语言、多模板。", "category": "productivity", "author": "Community", "version": "1.0.0", "icon": "✉️", "scope": "personal"},
    {"id": "notify_hook", "name": "Webhook 通知", "description": "通过 Webhook 发送通知到 Slack、钉钉、飞书。", "category": "integration", "author": "Community", "version": "1.0.0", "icon": "🔔", "scope": "all"},
    {"id": "csv_analyze", "name": "CSV 分析", "description": "读取和分析CSV数据文件，统计汇总、异常检测。", "category": "data", "author": "Community", "version": "1.0.0", "icon": "📊", "scope": "all"},
    {"id": "translate", "name": "翻译助手", "description": "多语言翻译，保持专业术语一致性。", "category": "ai", "author": "Community", "version": "1.0.0", "icon": "🌍", "scope": "all"},
    {"id": "meeting_notes", "name": "会议纪要", "description": "从聊天记录自动生成结构化会议纪要。", "category": "productivity", "author": "Community", "version": "1.0.0", "icon": "📝", "scope": "all"},
    {"id": "sentiment", "name": "情感分析", "description": "分析文本情感倾向，适用于舆情监控。", "category": "ai", "author": "Community", "version": "1.0.0", "icon": "💬", "scope": "all"},
]


async def get_catalog(category: str = "") -> list[dict]:
    if category:
        return [s for s in CATALOG if s["category"] == category]
    return CATALOG


async def get_categories() -> list[str]:
    return sorted(set(s["category"] for s in CATALOG))


async def get_installed_skills(user_id: str = "") -> list[dict]:
    db = await get_db()
    try:
        db.row_factory = __import__("aiosqlite").Row
        if user_id:
            cur = await db.execute("SELECT * FROM installed_skills WHERE user_id=? ORDER BY installed_at DESC", (user_id,))
        else:
            cur = await db.execute("SELECT * FROM installed_skills ORDER BY installed_at DESC")
        return [dict(r) for r in await cur.fetchall()]
    finally:
        await db.close()


async def install_skill(skill_id: str, user_id: str = "") -> dict | None:
    skill = next((s for s in CATALOG if s["id"] == skill_id), None)
    if not skill:
        return None
    db = await get_db()
    try:
        now = str(__import__("datetime").datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ"))
        sid = str(uuid.uuid4())
        await db.execute(
            "INSERT OR IGNORE INTO installed_skills (id, skill_id, user_id, name, description, category, author, version, icon, scope, installed_at, enabled) VALUES (?,?,?,?,?,?,?,?,?,?,?,1)",
            (sid, skill_id, user_id, skill["name"], skill["description"], skill["category"],
             skill["author"], skill["version"], skill["icon"], skill.get("scope", "all"), now))
        await db.commit()

        # Create skill directory if not exists, but preserve existing SKILL.md with tool defs
        skill_dir = SKILLS_DIR / skill_id
        skill_dir.mkdir(parents=True, exist_ok=True)
        (skill_dir / "scripts").mkdir(exist_ok=True)
        skmd_path = skill_dir / "SKILL.md"
        if not skmd_path.exists():
            skmd = f"""---
name: "{skill['name']}"
description: "{skill['description']}"
category: "community"
author: "{skill['author']}"
version: "{skill['version']}"
---

# {skill['name']}

{skill['description']}

## 使用

在对话中提及相关关键词，Agent 会自动调用此 Skill。
"""
            skmd_path.write_text(skmd, encoding="utf-8")
        return {**skill, "installed_at": now, "enabled": True}
    except Exception:
        return None
    finally:
        await db.close()


async def uninstall_skill(skill_id: str, user_id: str = "") -> bool:
    db = await get_db()
    try:
        await db.execute("DELETE FROM installed_skills WHERE skill_id=? AND user_id=?", (skill_id, user_id))
        await db.commit()
        # Remove skill directory
        import shutil
        skill_dir = SKILLS_DIR / skill_id
        if skill_dir.exists():
            shutil.rmtree(skill_dir)
        return True
    except Exception:
        return False
    finally:
        await db.close()


async def toggle_skill(skill_id: str, enabled: bool) -> bool:
    db = await get_db()
    try:
        await db.execute("UPDATE installed_skills SET enabled=? WHERE skill_id=?", (int(enabled), skill_id))
        await db.commit()
        return True
    except Exception:
        return False
    finally:
        await db.close()
