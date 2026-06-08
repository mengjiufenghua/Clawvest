"""Start backend and frontend dev servers concurrently."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent


def main():
    backend = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "api.app:app", "--host", "0.0.0.0", "--port", "8000", "--reload"],
        cwd=str(ROOT),
    )
    print("[backend] Started on http://localhost:8000")

    frontend_dir = ROOT / "frontend"
    if (frontend_dir / "package.json").exists():
        frontend = subprocess.Popen(
            ["npm", "run", "dev"],
            cwd=str(frontend_dir),
            shell=True,
        )
        print("[frontend] Started on http://localhost:5173")
    else:
        frontend = None
        print("[frontend] package.json not found, skipping")

    try:
        backend.wait()
    except KeyboardInterrupt:
        backend.terminate()
        if frontend:
            frontend.terminate()
        print("\nShutdown complete.")


if __name__ == "__main__":
    main()
