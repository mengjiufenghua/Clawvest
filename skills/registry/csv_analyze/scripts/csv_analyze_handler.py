"""csv_analyze handler."""
import sys, json, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent.parent))

DATA_DIR = Path(__file__).parent.parent.parent.parent.parent / "data" / "generated"
DATA_DIR.mkdir(parents=True, exist_ok=True)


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
