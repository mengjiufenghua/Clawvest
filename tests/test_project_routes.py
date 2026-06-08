"""Project endpoint tests."""

import pytest


@pytest.mark.asyncio
async def test_list_projects(client):
    resp = await client.get("/api/projects")
    assert resp.status_code == 200
    data = resp.json()
    assert "items" in data
    assert "total" in data
    assert isinstance(data["items"], list)


@pytest.mark.asyncio
async def test_filter_projects(client):
    resp = await client.get("/api/projects?region=shenzhen")
    assert resp.status_code == 200
    data = resp.json()
    for p in data["items"]:
        assert p.get("region") == "shenzhen" or p.get("region") == ""


@pytest.mark.asyncio
async def test_keyword_search(client):
    resp = await client.get("/api/projects?keyword=AI")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_project_not_found(client):
    resp = await client.get("/api/projects/nonexistent")
    assert resp.status_code == 404
