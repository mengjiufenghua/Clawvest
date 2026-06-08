"""Start backend API server — the quickest way to get running."""
import subprocess, sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
print("🦞 小投虾后端启动中...")
print("   Swagger 文档: http://localhost:8000/docs")
print("   Ctrl+C 停止")
subprocess.run(
    [sys.executable, "-m", "uvicorn", "api.app:app", "--host", "0.0.0.0", "--port", "8000", "--reload"],
    cwd=str(ROOT),
)
