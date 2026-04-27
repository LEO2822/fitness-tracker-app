from datetime import datetime

import httpx
import pytest
from fastapi.testclient import TestClient

from coach_backend.main import create_app


def test_health_returns_status_db_and_iso_timestamp() -> None:
    client = TestClient(create_app())

    response = client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["db"] in {"ready", "unknown", "down"}
    datetime.fromisoformat(body["ts"])


@pytest.mark.anyio
async def test_health_reports_db_ready_when_engine_initialised(
    app_client: httpx.AsyncClient,
) -> None:
    response = await app_client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["db"] == "ready"


@pytest.mark.anyio
async def test_health_reports_db_down_when_engine_not_initialised() -> None:
    from coach_backend.db import dispose_engine

    await dispose_engine()
    transport = httpx.ASGITransport(app=create_app())
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["db"] == "down"
