import json
from collections.abc import AsyncIterator

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from coach_backend.models import (
    CoachRequest,
    CoachStreamEvent,
    SafetyCheckRequest,
    SafetyStatus,
)
from coach_backend.safety import post_check
from coach_backend.service import CoachService, MissingGeminiApiKey
from coach_backend.settings import Settings, get_settings


def encode_sse(event: CoachStreamEvent) -> str:
    payload = event.model_dump(mode="json", by_alias=True, exclude_none=True)
    return (
        f"event: {event.type}\ndata: {json.dumps(payload, separators=(',', ':'))}\n\n"
    )


def get_coach_service(settings: Settings = Depends(get_settings)) -> CoachService:
    return CoachService(settings)


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="Fitness Tracker Coach API")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/api/coach/stream")
    async def stream_coach(
        payload: CoachRequest,
        service: CoachService = Depends(get_coach_service),
    ) -> StreamingResponse:
        async def events() -> AsyncIterator[str]:
            last_output = None
            try:
                async for output in service.stream_outputs(payload):
                    last_output = output
                    yield encode_sse(CoachStreamEvent(type="partial", output=output))
            except MissingGeminiApiKey as exc:
                yield encode_sse(CoachStreamEvent(type="error", message=str(exc)))
                return
            except Exception:
                yield encode_sse(
                    CoachStreamEvent(
                        type="error",
                        message="Coach backend could not complete the request.",
                    )
                )
                return

            if last_output is not None:
                yield encode_sse(CoachStreamEvent(type="final", output=last_output))

        return StreamingResponse(events(), media_type="text/event-stream")

    @app.post("/api/coach/safety-check", response_model=SafetyStatus)
    async def safety_check(payload: SafetyCheckRequest) -> SafetyStatus:
        return post_check(payload.text)

    return app


app = create_app()
