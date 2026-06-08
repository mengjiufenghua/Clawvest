"""Pytest fixtures."""

import pytest
from httpx import ASGITransport, AsyncClient

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import settings


@pytest.fixture(autouse=True)
def _override_db(tmp_path):
    db_path = tmp_path / "test.db"
    settings.database_path = str(db_path)


@pytest.fixture
async def client():
    from api.app import app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest.fixture
async def auth_token(client):
    resp = await client.post("/api/auth/register", json={
        "username": "testuser", "password": "test123", "nickname": "Test",
    })
    return resp.json()["token"]
