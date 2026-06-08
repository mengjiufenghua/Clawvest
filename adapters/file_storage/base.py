"""Abstract file storage interface."""

from abc import ABC, abstractmethod


class FileStorage(ABC):
    @abstractmethod
    async def save(self, file_bytes: bytes, filename: str) -> str:
        """Save file, return file_id (path)."""

    @abstractmethod
    def get_path(self, file_id: str) -> str:
        """Get local file path."""

    @abstractmethod
    def get_signed_url(self, file_id: str, expiry_seconds: int = 3600) -> str:
        """Get temporary access URL."""

    @abstractmethod
    def delete(self, file_id: str) -> bool:
        """Delete file."""
