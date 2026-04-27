import json
from collections.abc import AsyncGenerator

from fastapi.testclient import TestClient

from coach_backend.main import create_app, get_coach_service
from coach_backend.models import CoachOutput, CoachPlan, CoachRequest, SafetyStatus
from coach_backend.service import CoachService
from coach_backend.settings import Settings


def payload(message: str = "How should I structure tomorrow?") -> dict:
    return {
        "profile": {
            "name": "Asha",
            "age": 31,
            "level": "intermediate",
            "goal": "build_endurance",
            "weeklyHours": 4,
        },
        "activities": [
            {
                "id": "a1",
                "date": "2026-04-27",
                "type": "running",
                "description": "Easy run",
                "duration": 35,
                "intensity": 4,
                "feeling": "good",
            }
        ],
        "history": [{"role": "user", "content": "How is my week looking?"}],
        "userMessage": message,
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

    async def stream_outputs(
        self, request: CoachRequest
    ) -> AsyncGenerator[CoachOutput, None]:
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


def client_with_fake_service() -> TestClient:
    app = create_app()
    app.dependency_overrides[get_coach_service] = lambda: FakeCoachService()
    return TestClient(app)


def test_health_endpoint() -> None:
    client = TestClient(create_app())

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_stream_coach_reply_returns_final_validated_output() -> None:
    client = client_with_fake_service()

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


def test_unsafe_request_uses_backend_safety_response_before_model() -> None:
    app = create_app()
    app.dependency_overrides[get_coach_service] = lambda: CoachService(
        Settings(gemini_api_key=None)
    )
    client = TestClient(app)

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


def test_missing_gemini_key_streams_configuration_error() -> None:
    app = create_app()
    app.dependency_overrides[get_coach_service] = lambda: CoachService(
        Settings(gemini_api_key=None)
    )
    client = TestClient(app)

    response = client.post("/api/coach/stream", json=payload())

    events = parse_sse(response.text)
    assert events == [
        {"type": "error", "message": "GEMINI_API_KEY is not configured in local .env."}
    ]


def test_malformed_request_is_rejected() -> None:
    client = client_with_fake_service()

    response = client.post("/api/coach/stream", json={"userMessage": "hello"})

    assert response.status_code == 422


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
            "Access-Control-Request-Method": "POST",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_disallowed_origin_does_not_get_cors_header() -> None:
    client = TestClient(create_app())

    response = client.options(
        "/api/coach/stream",
        headers={
            "Origin": "https://evil.example.com",
            "Access-Control-Request-Method": "POST",
        },
    )

    assert "access-control-allow-origin" not in response.headers
