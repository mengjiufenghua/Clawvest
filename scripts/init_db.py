"""Initialize database: create tables and seed demo data."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from db.connection import init_db

if __name__ == "__main__":
    asyncio.run(init_db())
    print("Database initialized successfully.")
