"""Generate file/tool skill handlers."""
import json
from pathlib import Path

R = Path(__file__).parent.parent / "skills" / "registry"
D = Path(__file__).parent.parent / "data" / "generated"
D.mkdir(parents=True, exist_ok=True)

# Common preamble for all handlers
PRE = '''"""{} handler."""
import sys, json, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent.parent))

DATA_DIR = Path(__file__).parent.parent.parent.parent.parent / "data" / "generated"
DATA_DIR.mkdir(parents=True, exist_ok=True)

'''

HANDLERS = {
    "pptx/scripts/pptx_handler.py": PRE.format("pptx") + '''
async def handler(title: str = "", slides: str = "", filepath: str = "", **kwargs) -> dict:
    try:
        from pptx import Presentation
    except ImportError:
        return {"error": "python-pptx not installed. Run: pip install python-pptx"}
    prs = Presentation()
    slide_data = json.loads(slides) if isinstance(slides, str) else slides
    title_slide = prs.slides.add_slide(prs.slide_layouts[0])
    title_slide.shapes.title.text = title
    if slide_data and len(slide_data) > 0 and isinstance(slide_data[0], dict):
        try:
            title_slide.shapes.placeholders[1].text = slide_data[0].get("content", "")
        except Exception:
            pass
    for i, s in enumerate(slide_data[1:], 1):
        slide = prs.slides.add_slide(prs.slide_layouts[1])
        slide.shapes.title.text = s.get("title", f"Slide {i}")
        try:
            slide.shapes.placeholders[1].text = s.get("content", "")
        except Exception:
            slide.shapes.placeholders[1].text = str(s.get("content", ""))
    out_path = DATA_DIR / (filepath or "presentation.pptx")
    prs.save(str(out_path))
    return {"status": "ok", "filepath": str(out_path), "slides": len(slide_data)}
''',

    "pdf/scripts/pdf_handler.py": PRE.format("pdf") + '''
async def handler(filepath: str = "", action: str = "extract", **kwargs) -> dict:
    fp = Path(filepath)
    if not fp.exists():
        return {"error": f"File not found: {filepath}"}
    try:
        from PyPDF2 import PdfReader
    except ImportError:
        return {"error": "PyPDF2 not installed"}
    if action == "extract":
        reader = PdfReader(str(fp))
        text = ""
        for page in reader.pages:
            t = page.extract_text()
            if t:
                text += t + "\\n"
        return {"status": "ok", "pages": len(reader.pages), "text": text[:5000], "filepath": filepath}
    elif action == "info":
        reader = PdfReader(str(fp))
        info = reader.metadata
        return {"status": "ok", "pages": len(reader.pages), "title": str(info.title) if info and info.title else "", "author": str(info.author) if info and info.author else ""}
    return {"error": f"Unknown action: {action}"}
''',

    "csv_analyze/scripts/csv_handler.py": PRE.format("csv_analyze") + '''
async def handler(filepath: str = "", analysis: str = "summary", **kwargs) -> dict:
    import csv as _csv
    fp = Path(filepath)
    if not fp.exists():
        return {"error": f"File not found: {filepath}"}
    with open(str(fp), newline="", encoding="utf-8-sig") as f:
        reader = _csv.DictReader(f)
        rows = [row for row in reader]
    if not rows:
        return {"error": "CSV file is empty"}
    columns = list(rows[0].keys())
    if analysis == "columns":
        return {"status": "ok", "columns": columns, "count": len(rows)}
    elif analysis == "stats":
        stats = {}
        for col in columns:
            values = [r[col] for r in rows if r[col]]
            try:
                nums = [float(v) for v in values]
                stats[col] = {"min": min(nums), "max": max(nums), "avg": round(sum(nums)/len(nums), 2), "count": len(nums)}
            except ValueError:
                stats[col] = {"unique": len(set(values)), "top": max(set(values), key=values.count) if values else ""}
        return {"status": "ok", "stats": stats, "count": len(rows)}
    else:
        return {"status": "ok", "columns": columns, "count": len(rows), "sample": rows[:5]}
''',

    "markdown/scripts/markdown_handler.py": PRE.format("markdown") + '''
async def handler(content: str = "", source_format: str = "html", **kwargs) -> dict:
    if source_format == "html":
        try:
            from markdownify import markdownify as md
            result = md(content, heading_style="ATX")
            return {"status": "ok", "markdown": result.strip()}
        except ImportError:
            import re
            text = re.sub(r'<br\\s*/?>', '\\n', content)
            text = re.sub(r'<[^>]+>', '', text)
            text = re.sub(r'\\n{3,}', '\\n\\n', text)
            return {"status": "ok", "markdown": text.strip(), "note": "markdownify not installed, basic strip only"}
    else:
        return {"status": "ok", "text": content.strip()}
''',

    "data_viz/scripts/viz_handler.py": PRE.format("data_viz") + '''
async def handler(data: str = "", chart_type: str = "bar", title: str = "Chart", filepath: str = "", **kwargs) -> dict:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return {"error": "matplotlib not installed. Run: pip install matplotlib"}
    matplotlib.rcParams["font.sans-serif"] = ["SimHei", "DejaVu Sans"]
    matplotlib.rcParams["axes.unicode_minus"] = False
    points = json.loads(data) if isinstance(data, str) else data
    if not points:
        return {"error": "No data provided"}
    labels = [str(p.get("label", i)) for i, p in enumerate(points)]
    values = [p.get("value", 0) for p in points]
    fig, ax = plt.subplots(figsize=(10, 6))
    if chart_type == "bar":
        ax.bar(labels, values, color="#4F46E5")
    elif chart_type == "line":
        ax.plot(labels, values, marker="o", color="#4F46E5", linewidth=2)
    elif chart_type == "pie":
        ax.pie(values, labels=labels, autopct="%1.1f%%", startangle=90)
    ax.set_title(title)
    fig.tight_layout()
    out_path = DATA_DIR / (filepath or f"chart_{chart_type}.png")
    fig.savefig(str(out_path), dpi=150)
    plt.close(fig)
    return {"status": "ok", "filepath": str(out_path), "chart_type": chart_type, "points": len(points)}
''',

    "web_search/scripts/websearch_handler.py": PRE.format("web_search") + '''
async def handler(url: str = "", extract: str = "text", **kwargs) -> dict:
    try:
        import httpx
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            resp = await client.get(url, headers={"User-Agent": "Clawvest/1.0"})
            resp.raise_for_status()
            html = resp.text
    except Exception as e:
        return {"error": f"Failed to fetch URL: {str(e)}"}

    try:
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        if extract == "title":
            return {"status": "ok", "title": soup.title.string if soup.title else "", "url": url}
        else:
            text = soup.get_text(separator="\\n", strip=True)
            lines = [l.strip() for l in text.split("\\n") if l.strip()]
            return {"status": "ok", "text": "\\n".join(lines[:200]), "url": url, "length": len(lines)}
    except ImportError:
        import re
        text = re.sub(r"<script[^>]*>.*?</script>", "", html, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r"<style[^>]*>.*?</style>", "", text, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"\\s+", " ", text).strip()
        return {"status": "ok", "text": text[:3000], "url": url}
''',

    "notify_hook/scripts/notify_handler.py": PRE.format("notify_hook") + '''
async def handler(webhook_url: str = "", message: str = "", title: str = "", **kwargs) -> dict:
    import httpx
    payload = {}
    if "slack" in webhook_url:
        payload = {"text": f"*{title}*\\n{message}"} if title else {"text": message}
    elif "dingtalk" in webhook_url or "ding" in webhook_url:
        payload = {"msgtype": "text", "text": {"content": f"[{title}] {message}" if title else message}}
    elif "feishu" in webhook_url:
        payload = {"msg_type": "text", "content": {"text": f"{title}\\n{message}" if title else message}}
    else:
        payload = {"text": f"**{title}**\\n{message}" if title else message}
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(webhook_url, json=payload)
            return {"status": "ok" if resp.status_code < 400 else "failed", "http_status": resp.status_code}
    except Exception as e:
        return {"error": str(e)}
''',
}

if __name__ == "__main__":
    for fname, code in HANDLERS.items():
        p = R / fname
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(code.strip() + "\n", encoding="utf-8")
        print(f"Written: {fname}")
    print(f"Done: {len(HANDLERS)} file/tool handlers")
