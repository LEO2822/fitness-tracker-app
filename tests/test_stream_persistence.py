from collections.abc import AsyncGenerator, AsyncIterator

import httpx
import pytest

from coach_backend.main import create_app, get_coach_service
from coach_backend.models import CoachOutput, CoachPlan, CoachRequest, SafetyStatus
from coach_backend.service import CoachService
from coach_backend.settings import Settings


def _payload(conversation_id: str | None = None, message: str = "Plan my week") -> dict:
    body: dict = {
        "profile": {
            "name": "Asha",
            "age": 31,
            "level": "intermediate",
            "goal": "build_endurance",
            "weeklyHours": 4,
        },
        "activities": [],
        "history": [],
        "userMessage": message,
    }
    if conversation_id is not None:
        body["conversationId"] = conversation_id
    return body


class FixedCoachService(CoachService):
    def __init__(self, reply: str = "Easy aerobic run today.") -> None:
        super().__init__(Settings(gemini_api_key="x"))
        self._reply = reply

    async def stream_outputs(
        self, request: CoachRequest
    ) -> AsyncGenerator[CoachOutput, None]:
        yield CoachOutput(
            reply=self._reply,
            plan=CoachPlan(focus="Easy aerobic", next_steps=["Warm up"], cautions=[]),
            chips=["Next"],
            safety=SafetyStatus(),
        )


@pytest.fixture
async def stream_client(db_url: str) -> AsyncIterator[httpx.AsyncClient]:
    from coach_backend.db import init_engine

    init_engine(db_url)
    app = create_app()
    app.dependency_overrides[get_coach_service] = lambda: FixedCoachService(
        reply="Easy 30 minute aerobic session."
    )
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.mark.anyio
async def test_stream_persists_user_and_assistant_messages_when_conversation_id_provided(
    stream_client: httpx.AsyncClient,
) -> None:
    create = await stream_client.post(
        "/api/conversations", json={"title": "Coach session"}
    )
    convo_id = create.json()["id"]

    response = await stream_client.post(
        "/api/coach/stream", json=_payload(convo_id, "How is my week looking?")
    )
    assert response.status_code == 200

    listing = await stream_client.get(f"/api/conversations/{convo_id}/messages")
    body = listing.json()

    assert [(m["role"], m["content"]) for m in body] == [
        ("user", "How is my week looking?"),
        ("coach", "Easy 30 minute aerobic session."),
    ]


@pytest.mark.anyio
async def test_stream_without_conversation_id_does_not_persist(
    stream_client: httpx.AsyncClient,
) -> None:
    create = await stream_client.post("/api/conversations", json={})
    convo_id = create.json()["id"]

    response = await stream_client.post(
        "/api/coach/stream", json=_payload(None, "ephemeral question")
    )
    assert response.status_code == 200

    listing = await stream_client.get(f"/api/conversations/{convo_id}/messages")
    assert listing.json() == []


class FailingCoachService(CoachService):
    def __init__(self) -> None:
        super().__init__(Settings(gemini_api_key="x"))

    async def stream_outputs(
        self, request: CoachRequest
    ) -> AsyncGenerator[CoachOutput, None]:
        if False:  # pragma: no cover
            yield  # pragma: no cover
        raise RuntimeError("upstream model boom")


@pytest.fixture
async def failing_stream_client(db_url: str) -> AsyncIterator[httpx.AsyncClient]:
    from coach_backend.db import init_engine

    init_engine(db_url)
    app = create_app()
    app.dependency_overrides[get_coach_service] = lambda: FailingCoachService()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.mark.anyio
async def test_stream_failure_persists_user_message_only(
    failing_stream_client: httpx.AsyncClient,
) -> None:
    create = await failing_stream_client.post("/api/conversations", json={})
    convo_id = create.json()["id"]

    response = await failing_stream_client.post(
        "/api/coach/stream", json=_payload(convo_id, "How is my week looking?")
    )
    assert response.status_code == 200
    assert "error" in response.text

    listing = await failing_stream_client.get(f"/api/conversations/{convo_id}/messages")
    body = listing.json()

    assert [(m["role"], m["content"]) for m in body] == [
        ("user", "How is my week looking?"),
    ]


@pytest.mark.anyio
async def test_stream_with_unknown_conversation_returns_404(
    stream_client: httpx.AsyncClient,
) -> None:
    response = await stream_client.post(
        "/api/coach/stream",
        json=_payload("does-not-exist", "anything"),
    )
    assert response.status_code == 404


from coach_backend.models import TextDelta  # noqa: E402
from coach_backend.service import CoachStreamItem  # noqa: E402


class StreamingTextCoachService(CoachService):
    def __init__(self) -> None:
        super().__init__(Settings(gemini_api_key="x"))

    async def stream_outputs(
        self, request: CoachRequest
    ) -> AsyncGenerator[CoachStreamItem, None]:
        for chunk in ("Hello ", "there, ", "Asha."):
            yield TextDelta(delta=chunk)
        yield CoachOutput(
            reply="Hello there, Asha.",
            plan=CoachPlan(focus="Easy aerobic", next_steps=["Warm up"], cautions=[]),
            chips=["Next"],
            safety=SafetyStatus(),
        )


@pytest.fixture
async def text_stream_client(db_url: str) -> AsyncIterator[httpx.AsyncClient]:
    from coach_backend.db import init_engine

    init_engine(db_url)
    app = create_app()
    app.dependency_overrides[get_coach_service] = lambda: StreamingTextCoachService()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.mark.anyio
async def test_stream_emits_text_deltas_then_final(
    text_stream_client: httpx.AsyncClient,
) -> None:
    response = await text_stream_client.post(
        "/api/coach/stream", json=_payload(None, "Plan my week")
    )
    assert response.status_code == 200
    body = response.text

    assert "event: text" in body
    text_blocks = [
        block for block in body.strip().split("\n\n") if block.startswith("event: text")
    ]
    assert len(text_blocks) == 3
    assert '"delta":"Hello "' in body
    assert '"delta":"there, "' in body
    assert '"delta":"Asha."' in body
    assert "event: final" in body


@pytest.mark.anyio
async def test_stream_persists_accumulated_text_when_conversation_id_provided(
    text_stream_client: httpx.AsyncClient,
) -> None:
    create = await text_stream_client.post("/api/conversations", json={})
    convo_id = create.json()["id"]

    response = await text_stream_client.post(
        "/api/coach/stream",
        json=_payload(convo_id, "How is my week looking?"),
    )
    assert response.status_code == 200

    listing = await text_stream_client.get(f"/api/conversations/{convo_id}/messages")
    body = listing.json()
    assert [(m["role"], m["content"]) for m in body] == [
        ("user", "How is my week looking?"),
        ("coach", "Hello there, Asha."),
    ]
