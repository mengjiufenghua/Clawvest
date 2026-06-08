"""pdf handler."""
import sys, json, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent.parent))

DATA_DIR = Path(__file__).parent.parent.parent.parent.parent / "data" / "generated"
DATA_DIR.mkdir(parents=True, exist_ok=True)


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
                text += t + "\n"
        return {"status": "ok", "pages": len(reader.pages), "text": text[:5000], "filepath": filepath}
    elif action == "info":
        reader = PdfReader(str(fp))
        info = reader.metadata
        return {"status": "ok", "pages": len(reader.pages), "title": str(info.title) if info and info.title else "", "author": str(info.author) if info and info.author else ""}
    return {"error": f"Unknown action: {action}"}
