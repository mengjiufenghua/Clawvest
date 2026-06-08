"""Local filesystem file storage implementation."""

import hashlib
import hmac
import time
import uuid
from pathlib import Path

from config.settings import settings
from adapters.file_storage.base import FileStorage


class LocalFileStorage(FileStorage):
    def __init__(self):
        self.base_dir = Path(settings.upload_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self._secret = settings.jwt_secret.encode()

    async def save(self, file_bytes: bytes, filename: str) -> str:
        dir_id = str(uuid.uuid4())[:8]
        file_dir = self.base_dir / dir_id
        file_dir.mkdir(parents=True, exist_ok=True)
        file_path = file_dir / filename
        file_path.write_bytes(file_bytes)
        return f"{dir_id}/{filename}"

    def get_path(self, file_id: str) -> str:
        return str(self.base_dir / file_id)

    def get_signed_url(self, file_id: str, expiry_seconds: int = 3600) -> str:
        expires = int(time.time()) + expiry_seconds
        msg = f"{file_id}:{expires}".encode()
        sig = hmac.new(self._secret, msg, hashlib.sha256).hexdigest()[:32]
        return f"/api/files/{file_id}?expires={expires}&sig={sig}"

    def verify_signed_url(self, file_id: str, expires: int, sig: str) -> bool:
        if int(time.time()) > expires:
            return False
        msg = f"{file_id}:{expires}".encode()
        expected = hmac.new(self._secret, msg, hashlib.sha256).hexdigest()[:32]
        return hmac.compare_digest(expected, sig)

    def delete(self, file_id: str) -> bool:
        path = Path(self.get_path(file_id))
        if path.exists():
            path.unlink()
            parent = path.parent
            if not any(parent.iterdir()):
                parent.rmdir()
            return True
        return False


_local_storage: LocalFileStorage | None = None


def get_file_storage() -> LocalFileStorage:
    global _local_storage
    if _local_storage is None:
        _local_storage = LocalFileStorage()
    return _local_storage
