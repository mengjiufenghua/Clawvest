"""Word handler — create .docx files using python-docx."""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent.parent))

DATA_DIR = Path(__file__).parent.parent.parent.parent.parent / "data" / "generated"
DATA_DIR.mkdir(parents=True, exist_ok=True)


async def handler(title: str = "", content: str = "", filepath: str = "", **kwargs) -> dict:
    try:
        from docx import Document
        from docx.shared import Pt, Inches
    except ImportError:
        return {"error": "python-docx not installed. Run: pip install python-docx"}

    doc = Document()
    doc.add_heading(title, level=1)

    for paragraph in content.split("\n\n"):
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        if paragraph.startswith("## "):
            doc.add_heading(paragraph[3:], level=2)
        elif paragraph.startswith("### "):
            doc.add_heading(paragraph[4:], level=3)
        elif paragraph.startswith("- "):
            for line in paragraph.split("\n"):
                if line.startswith("- "):
                    doc.add_paragraph(line[2:], style="List Bullet")
        elif paragraph.startswith("1. "):
            for line in paragraph.split("\n"):
                if line.strip() and line[0].isdigit():
                    doc.add_paragraph(line.split(". ", 1)[1] if ". " in line else line, style="List Number")
        else:
            doc.add_paragraph(paragraph)

    out_path = DATA_DIR / (filepath or "document.docx")
    doc.save(str(out_path))
    return {"status": "ok", "filepath": str(out_path), "title": title}
