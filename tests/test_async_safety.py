import asyncio
import time
from unittest.mock import patch

import httpx
import pytest

from coach_backend.main import create_app
from coach_backend.models import SafetyStatus


SLEEP_PER_CALL = 0.2
CONCURRENT_REQUESTS = 5


def _slow_post_check(_: str) -> SafetyStatus:
    time.sleep(SLEEP_PER_CALL)
    return SafetyStatus()


@pytest.mark.anyio
async def test_safety_check_does_not_block_event_loop() -> None:
    """Concurrent /api/coach/safety-check requests must run in a threadpool.

    Total wall time should be far less than N x per-call sleep (allow 2x margin),
    proving the sync regex is offloaded and the event loop stays free.
    """
    app = create_app()
    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        with patch("coach_backend.main.post_check", side_effect=_slow_post_check):
            start = time.perf_counter()
            responses = await asyncio.gather(
                *(
                    client.post("/api/coach/safety-check", json={"text": "hello"})
                    for _ in range(CONCURRENT_REQUESTS)
                )
            )
            elapsed = time.perf_counter() - start

    assert all(r.status_code == 200 for r in responses)
    assert elapsed < SLEEP_PER_CALL * CONCURRENT_REQUESTS * 0.5, (
        f"safety-check appears to block the event loop: {elapsed:.2f}s "
        f"for {CONCURRENT_REQUESTS} x {SLEEP_PER_CALL}s sleeps"
    )


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"
