"""markdown handler."""
import sys, json, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent.parent))

DATA_DIR = Path(__file__).parent.parent.parent.parent.parent / "data" / "generated"
DATA_DIR.mkdir(parents=True, exist_ok=True)


async def handler(content: str = "", source_format: str = "html", **kwargs) -> dict:
    if source_format == "html":
        try:
            from markdownify import markdownify as md
            result = md(content, heading_style="ATX")
            return {"status": "ok", "markdown": result.strip()}
        except ImportError:
            import re
            text = re.sub(r'<br\s*/?>', '\n', content)
            text = re.sub(r'<[^>]+>', '', text)
            text = re.sub(r'\n{3,}', '\n\n', text)
            return {"status": "ok", "markdown": text.strip(), "note": "markdownify not installed, basic strip only"}
    else:
        return {"status": "ok", "text": content.strip()}
