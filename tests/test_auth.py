"""Auth endpoint tests."""

import pytest


@pytest.mark.asyncio
async def test_register(client):
    resp = await client.post("/api/auth/register", json={
        "username": "newuser", "password": "123456", "nickname": "New",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert "token" in data
    assert data["user"]["username"] == "newuser"


@pytest.mark.asyncio
async def test_login(client):
    await client.post("/api/auth/register", json={
        "username": "loginuser", "password": "123456",
    })
    resp = await client.post("/api/auth/login", json={
        "username": "loginuser", "password": "123456",
    })
    assert resp.status_code == 200
    assert "token" in resp.json()


@pytest.mark.asyncio
async def test_login_invalid(client):
    resp = await client.post("/api/auth/login", json={
        "username": "nobody", "password": "wrong",
    })
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_me(auth_token, client):
    resp = await client.get("/api/auth/me", headers={
        "Authorization": f"Bearer {auth_token}",
    })
    assert resp.status_code == 200
    assert resp.json()["user"]["username"] == "testuser"


@pytest.mark.asyncio
async def test_set_role(auth_token, client):
    resp = await client.post("/api/auth/role", json={"role": "investor"}, headers={
        "Authorization": f"Bearer {auth_token}",
    })
    assert resp.status_code == 200
    assert resp.json()["user"]["role"] == "investor"
