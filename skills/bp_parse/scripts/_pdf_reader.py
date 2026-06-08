"""PDF text extraction utility."""

import io
from pathlib import Path


def extract_text(file_path: str) -> str:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    suffix = path.suffix.lower()

    if suffix == ".pdf":
        from PyPDF2 import PdfReader
        reader = PdfReader(str(path))
        texts = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                texts.append(text)
        return "\n".join(texts)

    if suffix in (".pptx", ".ppt"):
        return "[PPT parsing not implemented in MVP]"

    raise ValueError(f"Unsupported file type: {suffix}")


def has_text_content(text: str) -> bool:
    """Check if extracted text has meaningful content (not just scanned images)."""
    cleaned = text.strip()
    return len(cleaned) > 100
