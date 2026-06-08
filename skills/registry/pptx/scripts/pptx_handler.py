"""pptx handler."""
import sys, json, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent.parent))

DATA_DIR = Path(__file__).parent.parent.parent.parent.parent / "data" / "generated"
DATA_DIR.mkdir(parents=True, exist_ok=True)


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
