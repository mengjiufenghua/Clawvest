"""User model and database queries."""

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

import bcrypt

from db.connection import get_db


@dataclass
class User:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    username: str = ""
    password_hash: str = ""
    nickname: str = ""
    avatar_url: str = ""
    role: str = ""  # 'investor', 'founder', 'admin', ''
    status: str = "active"
    bio: str = ""
    title: str = ""
    created_at: str = ""
    updated_at: str = ""

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "username": self.username,
            "nickname": self.nickname,
            "avatar_url": self.avatar_url,
            "role": self.role,
            "status": self.status,
            "bio": self.bio,
            "title": self.title,
            "created_at": self.created_at,
        }

    @staticmethod
    def hash_password(password: str) -> str:
        return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

    @staticmethod
    def verify_password(password: str, password_hash: str) -> bool:
        return bcrypt.checkpw(password.encode(), password_hash.encode())


async def create_user(username: str, password: str, nickname: str = "") -> User | None:
    db = await get_db()
    try:
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        user_id = str(uuid.uuid4())
        password_hash = User.hash_password(password)
        await db.execute(
            """INSERT INTO users (id, username, password_hash, nickname, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (user_id, username, password_hash, nickname or username, now, now),
        )
        await db.commit()
        return User(
            id=user_id, username=username, password_hash=password_hash,
            nickname=nickname or username, created_at=now, updated_at=now,
        )
    except Exception:
        return None
    finally:
        await db.close()


async def get_user_by_username(username: str) -> User | None:
    db = await get_db()
    try:
        async with db.execute(
            "SELECT * FROM users WHERE username = ? AND status = 'active'",
            (username,),
        ) as cur:
            row = await cur.fetchone()
            if row:
                return User(**dict(row))
    finally:
        await db.close()
    return None


async def get_user_by_id(user_id: str) -> User | None:
    db = await get_db()
    try:
        async with db.execute(
            "SELECT * FROM users WHERE id = ? AND status = 'active'",
            (user_id,),
        ) as cur:
            row = await cur.fetchone()
            if row:
                return User(**dict(row))
    finally:
        await db.close()
    return None


async def update_user_role(user_id: str, role: str) -> bool:
    db = await get_db()
    try:
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        await db.execute(
            "UPDATE users SET role = ?, updated_at = ? WHERE id = ?",
            (role, now, user_id),
        )
        await db.commit()
        return True
    except Exception:
        return False
    finally:
        await db.close()

async def search_users(query: str) -> list[dict]:
    db = await get_db()
    try:
        db.row_factory = __import__("aiosqlite").Row
        if query:
            cur = await db.execute(
                "SELECT id, username, nickname, avatar_url, bio, title, role FROM users WHERE status='active' AND (username LIKE ? OR nickname LIKE ?) AND role != 'admin' LIMIT 50",
                (f"%{query}%", f"%{query}%"))
        else:
            cur = await db.execute(
                "SELECT id, username, nickname, avatar_url, bio, title, role FROM users WHERE status='active' AND role != 'admin' ORDER BY role, nickname LIMIT 100")
        return [dict(r) for r in await cur.fetchall()]
    finally:
        await db.close()


async def update_user_profile(user_id: str, nickname: str = "", bio: str = "", title: str = "") -> bool:
    db = await get_db()
    try:
        now = __import__("datetime").datetime.now(__import__("datetime").timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        fields = []
        params = []
        if nickname:
            fields.append("nickname=?")
            params.append(nickname)
        if bio or bio == "":
            fields.append("bio=?")
            params.append(bio)
        if title or title == "":
            fields.append("title=?")
            params.append(title)
        if fields:
            fields.append("updated_at=?")
            params.append(now)
            params.append(user_id)
            await db.execute(f"UPDATE users SET {','.join(fields)} WHERE id=?", params)
            await db.commit()
        return True
    except Exception:
        return False
    finally:
        await db.close()
