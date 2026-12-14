"""Tests for the EcoTrack HTTP application boundary."""

import asyncio

import httpx

from ecotrack.api import app


async def _get(path: str) -> httpx.Response:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://testserver",
    ) as client:
        return await client.get(path)


def test_liveness_endpoint_returns_ok():
    response = asyncio.run(_get("/health/live"))

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness_endpoint_returns_ready():
    response = asyncio.run(_get("/health/ready"))

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_openapi_documents_health_endpoints():
    response = asyncio.run(_get("/openapi.json"))

    assert response.status_code == 200
    paths = response.json()["paths"]
    assert "/health/live" in paths
    assert "/health/ready" in paths
