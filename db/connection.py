import os
import sqlite3
from pathlib import Path

import aiosqlite

from config.settings import settings

_DB_PATH: str | None = None


def _ensure_data_dir():
    db_path = Path(settings.database_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return str(db_path)


def get_db_path() -> str:
    global _DB_PATH
    if _DB_PATH is None:
        _DB_PATH = _ensure_data_dir()
    return _DB_PATH


async def get_db() -> aiosqlite.Connection:
    db = await aiosqlite.connect(get_db_path())
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA journal_mode=WAL")
    await db.execute("PRAGMA foreign_keys=ON")
    return db


def get_sync_db() -> sqlite3.Connection:
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


async def init_db():
    """Create tables if not exist. Seed data only on first run."""
    schema_path = Path(__file__).parent / "schema.sql"
    seed_path = Path(__file__).parent / "seed.sql"
    seed_ext_path = Path(__file__).parent / "seed_extended.sql"
    db = await get_db()
    try:
        # Check if DB already initialized
        cur = await db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
        row = await cur.fetchone()
        if row is None:
            schema_sql = schema_path.read_text(encoding="utf-8")
            await db.executescript(schema_sql)
            await db.commit()

        # Only seed if users table is empty (first run)
        cur = await db.execute("SELECT COUNT(*) FROM users")
        row = await cur.fetchone()
        if row and row[0] == 0:
            seed_sql = seed_path.read_text(encoding="utf-8")
            await db.executescript(seed_sql)
            if seed_ext_path.exists():
                import re
                seed_ext_sql = seed_ext_path.read_text(encoding="utf-8")
                tuples = re.findall(r"\('([^']+)', '([^']+)', '([^']+)', '([^']+)', '([^']+)', '([^']+)'\)", seed_ext_sql)
                for uid, uname, phash, nick, role, status in tuples:
                    await db.execute(
                        "INSERT OR IGNORE INTO users (id, username, password_hash, nickname, role, status) VALUES (?,?,?,?,?,?)",
                        (uid, uname, phash, nick, role, status))
            await db.commit()
    finally:
        await db.close()
