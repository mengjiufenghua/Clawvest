"""Excel handler — create and read .xlsx files using openpyxl."""
import sys, json, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent.parent))

DATA_DIR = Path(__file__).parent.parent.parent.parent.parent / "data" / "generated"
DATA_DIR.mkdir(parents=True, exist_ok=True)


async def handler(action: str = "create", data: str = "", filepath: str = "", **kwargs) -> dict:
    try:
        from openpyxl import Workbook, load_workbook
    except ImportError:
        return {"error": "openpyxl not installed. Run: pip install openpyxl"}

    if action == "create":
        rows = json.loads(data) if isinstance(data, str) else data
        wb = Workbook()
        ws = wb.active
        ws.title = kwargs.get("sheet_name", "Sheet1")
        headers = kwargs.get("headers")
        if headers:
            if isinstance(headers, str):
                headers = json.loads(headers)
            ws.append(headers)
        for row in rows:
            if isinstance(row, dict):
                row = list(row.values())
            ws.append(row)
        out_path = DATA_DIR / (filepath or "output.xlsx")
        wb.save(str(out_path))
        return {"status": "ok", "filepath": str(out_path), "rows": len(rows)}

    elif action == "read":
        fp = Path(filepath)
        if not fp.exists():
            return {"error": f"File not found: {filepath}"}
        wb = load_workbook(str(fp))
        ws = wb.active
        rows = []
        for row in ws.iter_rows(values_only=True):
            rows.append(list(row))
        return {"status": "ok", "sheet": ws.title, "rows": rows, "count": len(rows)}

    return {"error": f"Unknown action: {action}"}
