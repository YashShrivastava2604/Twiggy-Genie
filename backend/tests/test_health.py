from unittest.mock import patch

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.exc import OperationalError

from app.main import app


@pytest.fixture
async def client():
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as test_client:
        yield test_client


async def test_root(client):
    response = await client.get("/")

    assert response.status_code == 200
    assert response.json()["name"] == "Twiggy Genie"


async def test_health_check(client):
    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


async def test_readiness_database_unavailable(client):
    with patch(
        "sqlalchemy.ext.asyncio.AsyncEngine.connect",
        side_effect=OperationalError(
            "SELECT 1",
            {},
            Exception("Database unavailable"),
        ),
    ):
        response = await client.get("/health/ready")

    assert response.status_code == 503
    assert response.json() == {
        "status": "not_ready",
        "database": "unavailable",
    }
