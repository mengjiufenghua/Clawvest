"""Synchronous database helpers for CLI scripts."""

from db.connection import get_sync_db


def execute(sql: str, params: tuple = ()) -> int:
    conn = get_sync_db()
    cur = conn.execute(sql, params)
    conn.commit()
    conn.close()
    return cur.lastrowid


def fetch_one(sql: str, params: tuple = ()) -> dict | None:
    conn = get_sync_db()
    row = conn.execute(sql, params).fetchone()
    conn.close()
    if row:
        return dict(row)
    return None


def fetch_all(sql: str, params: tuple = ()) -> list[dict]:
    conn = get_sync_db()
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(row) for row in rows]
