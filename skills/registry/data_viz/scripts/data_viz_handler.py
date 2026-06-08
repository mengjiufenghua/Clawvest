"""data_viz handler."""
import sys, json, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent.parent))

DATA_DIR = Path(__file__).parent.parent.parent.parent.parent / "data" / "generated"
DATA_DIR.mkdir(parents=True, exist_ok=True)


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
