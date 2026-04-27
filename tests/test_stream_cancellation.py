import asyncio
from collections.abc import AsyncGenerator

import httpx
import pytest

from coach_backend.main import create_app, get_coach_service
from coach_backend.models import CoachOutput, CoachPlan, CoachRequest, SafetyStatus
from coach_backend.service import CoachService
from coach_backend.settings import Settings


def _payload() -> dict:
    return {
        "profile": {
            "name": "Asha",
            "age": 31,
            "level": "intermediate",
            "goal": "build_endurance",
            "weeklyHours": 4,
        },
        "activities": [],
        "history": [],
        "userMessage": "Plan my week",
    }


class CountingCoachService(CoachService):
    def __init__(self) -> None:
        super().__init__(Settings(gemini_api_key="x"))
        self.iterations = 0
        self.closed = False

    async def stream_outputs(
        self, request: CoachRequest
    ) -> AsyncGenerator[CoachOutput, None]:
        try:
            for _ in range(1000):
                self.iterations += 1
                yield CoachOutput(
                    reply=f"chunk {self.iterations}",
                    plan=CoachPlan(
                        focus="Easy aerobic",
                        next_steps=["Warm up"],
                        cautions=[],
                    ),
                    chips=["More"],
                    safety=SafetyStatus(),
                )
                await asyncio.sleep(0.02)
        finally:
            self.closed = True


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.anyio
async def test_stream_stops_iterating_when_consumer_cancels() -> None:
    """Cancelling the in-flight stream task must stop the backend generator quickly.

    Without proper cancellation propagation, the generator would keep running
    until 1000 iterations (~20s) — wasting CPU and any downstream LLM tokens.
    """
    service = CountingCoachService()
    app = create_app()
    app.dependency_overrides[get_coach_service] = lambda: service

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:

        async def consume_a_bit() -> None:
            async with client.stream(
                "POST", "/api/coach/stream", json=_payload()
            ) as response:
                assert response.status_code == 200
                async for line in response.aiter_lines():
                    if line.startswith("data:"):
                        return

        task = asyncio.create_task(consume_a_bit())
        await asyncio.sleep(0.1)
        task.cancel()
        try:
            await task
        except (asyncio.CancelledError, BaseException):
            pass

        iterations_at_cancel = service.iterations
        await asyncio.sleep(0.3)
        iterations_after_wait = service.iterations

    assert service.closed, "stream_outputs generator was never finalised"
    assert iterations_at_cancel < 1000
    assert iterations_after_wait - iterations_at_cancel <= 3, (
        f"generator kept running after cancel: "
        f"{iterations_at_cancel} -> {iterations_after_wait}"
    )
