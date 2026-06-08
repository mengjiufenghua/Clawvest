"""User file space model and queries."""

import uuid
from dataclasses import dataclass, field

from db.connection import get_db


@dataclass
class UserFile:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = ""
    filename: str = ""
    file_path: str = ""
    file_size: int = 0
    file_type: str = ""
    created_at: str = ""

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "filename": self.filename,
            "file_path": self.file_path,
            "file_size": self.file_size,
            "file_type": self.file_type,
            "created_at": self.created_at,
        }


async def create_user_file(
    user_id: str, filename: str, file_path: str, file_size: int, file_type: str = ""
) -> UserFile | None:
    db = await get_db()
    try:
        now = __import__("datetime").datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ")
        file_id = str(uuid.uuid4())
        await db.execute(
            """INSERT INTO user_files (id, user_id, filename, file_path, file_size, file_type, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (file_id, user_id, filename, file_path, file_size, file_type, now),
        )
        await db.commit()
        return UserFile(id=file_id, user_id=user_id, filename=filename,
                        file_path=file_path, file_size=file_size,
                        file_type=file_type, created_at=now)
    except Exception:
        await db.rollback()
        return None
    finally:
        await db.close()


async def list_user_files(user_id: str, page: int = 1, page_size: int = 50) -> tuple[list[dict], int]:
    db = await get_db()
    try:
        async with db.execute(
            "SELECT COUNT(*) FROM user_files WHERE user_id = ?", (user_id,)
        ) as cur:
            row = await cur.fetchone()
            total = row[0] if row else 0

        async with db.execute(
            "SELECT * FROM user_files WHERE user_id = ? ORDER BY created_at DESC LIMIT ? OFFSET ?",
            (user_id, page_size, (page - 1) * page_size),
        ) as cur:
            rows = await cur.fetchall()
        return [dict(row) for row in rows], total
    finally:
        await db.close()


async def get_user_file(file_id: str) -> UserFile | None:
    db = await get_db()
    try:
        async with db.execute(
            "SELECT * FROM user_files WHERE id = ?", (file_id,)
        ) as cur:
            row = await cur.fetchone()
            if row:
                return UserFile(**dict(row))
    finally:
        await db.close()
    return None


async def delete_user_file(file_id: str, user_id: str) -> bool:
    db = await get_db()
    try:
        async with db.execute(
            "SELECT file_path FROM user_files WHERE id = ? AND user_id = ?",
            (file_id, user_id),
        ) as cur:
            row = await cur.fetchone()
        if not row:
            return False
        file_path = row["file_path"]
        await db.execute(
            "DELETE FROM user_files WHERE id = ? AND user_id = ?",
            (file_id, user_id),
        )
        await db.commit()
        # Delete actual file
        import os
        if os.path.exists(file_path):
            os.remove(file_path)
        return True
    except Exception:
        return False
    finally:
        await db.close()
