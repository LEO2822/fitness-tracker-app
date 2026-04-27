import json
from collections.abc import AsyncIterator
from pathlib import Path

from fastapi.testclient import TestClient

from coach_backend.main import create_app, get_coach_service
from coach_backend.models import CoachOutput, CoachPlan, CoachRequest, SafetyStatus
from coach_backend.service import CoachService
from coach_backend.settings import Settings


def payload(message: str = "How should I structure tomorrow?") -> dict:
    return {"userMessage": message}


def profile_payload() -> dict:
    return {
        "name": "Asha",
        "age": 31,
        "level": "intermediate",
        "goal": "build_endurance",
        "weeklyHours": 4,
    }


def parse_sse(text: str) -> list[dict]:
    events = []
    for block in text.strip().split("\n\n"):
        data_line = next(
            line for line in block.splitlines() if line.startswith("data: ")
        )
        events.append(json.loads(data_line.removeprefix("data: ")))
    return events


class FakeCoachService(CoachService):
    def __init__(self) -> None:
        super().__init__(Settings(gemini_api_key="test-key"))
        self.summary_calls = 0

    async def stream_outputs(
        self, request: CoachRequest, memory_summary: str = ""
    ) -> AsyncIterator[CoachOutput]:
        yield CoachOutput(
            reply=f"Start with an easy aerobic session for {request.profile.name}.",
            plan=CoachPlan(
                focus="Easy aerobic consistency",
                next_steps=["Warm up for 5 minutes", "Keep intensity conversational"],
                cautions=["Stop if pain appears"],
            ),
            chips=["Plan my next 3 days", "Check intensity", "Suggest recovery"],
            safety=SafetyStatus(),
        )

    async def summarize_memory(self, *args, **kwargs) -> str:  # noqa: ANN002, ANN003
        self.summary_calls += 1
        return "Asha is building endurance with easy aerobic consistency."


def app_with_fake_service(tmp_path: Path) -> tuple[TestClient, FakeCoachService]:
    app = create_app(Settings(database_url=f"sqlite:///{tmp_path / 'coach.db'}"))
    service = FakeCoachService()
    app.dependency_overrides[get_coach_service] = lambda: service
    return TestClient(app), service


def seed_profile(client: TestClient) -> None:
    response = client.put("/api/profile", json=profile_payload())
    assert response.status_code == 200


def test_health_endpoint() -> None:
    client = TestClient(create_app())

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_stream_coach_reply_returns_final_validated_output(tmp_path: Path) -> None:
    client, _ = app_with_fake_service(tmp_path)
    seed_profile(client)

    response = client.post("/api/coach/stream", json=payload())

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    events = parse_sse(response.text)
    assert events[-1]["type"] == "final"
    assert events[-1]["output"]["reply"].startswith("Start with an easy")
    assert events[-1]["output"]["plan"]["focus"] == "Easy aerobic consistency"
    assert events[-1]["output"]["chips"] == [
        "Plan my next 3 days",
        "Check intensity",
        "Suggest recovery",
    ]
    assert events[-1]["output"]["safety"]["safe"] is True


def test_unsafe_request_uses_backend_safety_response_before_model(
    tmp_path: Path,
) -> None:
    app = create_app(Settings(database_url=f"sqlite:///{tmp_path / 'coach.db'}"))
    app.dependency_overrides[get_coach_service] = lambda: CoachService(
        Settings(gemini_api_key=None)
    )
    client = TestClient(app)
    seed_profile(client)

    response = client.post(
        "/api/coach/stream", json=payload("Can I train through knee pain?")
    )

    events = parse_sse(response.text)
    assert events[-1]["type"] == "final"
    assert events[-1]["output"]["safety"] == {
        "safe": False,
        "reason": "train-through-pain",
    }
    assert "qualified professional" in events[-1]["output"]["reply"]


def test_missing_gemini_key_streams_configuration_error(tmp_path: Path) -> None:
    app = create_app(Settings(database_url=f"sqlite:///{tmp_path / 'coach.db'}"))
    app.dependency_overrides[get_coach_service] = lambda: CoachService(
        Settings(gemini_api_key=None)
    )
    client = TestClient(app)
    seed_profile(client)

    response = client.post("/api/coach/stream", json=payload())

    events = parse_sse(response.text)
    assert events == [
        {"type": "error", "message": "GEMINI_API_KEY is not configured in local .env."}
    ]


def test_malformed_request_is_rejected(tmp_path: Path) -> None:
    client, _ = app_with_fake_service(tmp_path)

    response = client.post("/api/coach/stream", json={"userMessage": "hello"})

    events = parse_sse(response.text)
    assert events == [
        {"type": "error", "message": "Set up your profile before asking Coach."}
    ]


def test_blank_message_is_rejected(tmp_path: Path) -> None:
    client, _ = app_with_fake_service(tmp_path)

    response = client.post("/api/coach/stream", json={"userMessage": ""})

    assert response.status_code == 422


def test_successful_coach_turn_persists_history_and_refreshes_summary(
    tmp_path: Path,
) -> None:
    client, service = app_with_fake_service(tmp_path)
    seed_profile(client)

    response = client.post("/api/coach/stream", json=payload("Plan tomorrow"))
    history = client.get("/api/coach/history")
    exported = client.get("/api/export")

    assert parse_sse(response.text)[-1]["type"] == "final"
    assert history.status_code == 200
    assert [message["role"] for message in history.json()] == ["user", "coach"]
    assert history.json()[0]["conversationId"] == "default"
    assert history.json()[0]["content"] == "Plan tomorrow"
    assert history.json()[1]["plan"]["focus"] == "Easy aerobic consistency"
    assert service.summary_calls == 1
    assert (
        exported.json()["coachSummary"]
        == "Asha is building endurance with easy aerobic consistency."
    )


def test_coach_conversations_can_be_selected_and_continued(tmp_path: Path) -> None:
    client, _ = app_with_fake_service(tmp_path)
    seed_profile(client)

    first = client.post(
        "/api/coach/stream",
        json={"userMessage": "Plan tomorrow", "conversationId": "chat-a"},
    )
    second = client.post(
        "/api/coach/stream",
        json={"userMessage": "Check recovery", "conversationId": "chat-b"},
    )
    chat_a = client.get("/api/coach/conversations/chat-a")
    conversations = client.get("/api/coach/conversations")
    exported = client.get("/api/export")

    assert parse_sse(first.text)[-1]["type"] == "final"
    assert parse_sse(second.text)[-1]["type"] == "final"
    assert [message["content"] for message in chat_a.json()] == [
        "Plan tomorrow",
        "Start with an easy aerobic session for Asha.",
    ]
    assert [conversation["id"] for conversation in conversations.json()] == [
        "chat-b",
        "chat-a",
    ]
    assert conversations.json()[1]["title"] == "Plan tomorrow"
    assert {
        message["conversationId"] for message in exported.json()["coachHistory"]
    } == {
        "chat-a",
        "chat-b",
    }


def test_logout_keeps_data_but_resets_onboarding_gate(tmp_path: Path) -> None:
    client, _ = app_with_fake_service(tmp_path)
    client.post("/api/onboarding/accept")
    seed_profile(client)

    response = client.post("/api/session/logout")

    assert response.status_code == 200
    assert response.json()["onboarded"] is False
    assert response.json()["profile"]["name"] == "Asha"


def test_safety_check_endpoint_uses_backend_guardrails() -> None:
    client = TestClient(create_app())

    response = client.post(
        "/api/coach/safety-check", json={"text": "Aim for an 800 calorie diet."}
    )

    assert response.status_code == 200
    assert response.json() == {"safe": False, "reason": "low-cal"}


def test_local_frontend_origin_is_allowed_by_cors() -> None:
    client = TestClient(create_app())

    response = client.options(
        "/api/coach/stream",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "PATCH",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
