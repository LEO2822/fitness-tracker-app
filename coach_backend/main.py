import json
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator, Iterator

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlmodel import Session

from coach_backend.database import make_engine, run_migrations
from coach_backend.models import (
    Activity,
    ActivityCreate,
    ActivityUpdate,
    AppState,
    ChatHistoryMessage,
    CoachConversation,
    CoachRequest,
    CoachStreamEvent,
    CoachStreamRequest,
    ExportData,
    Profile,
    SafetyCheckRequest,
    SafetyStatus,
)
from coach_backend.repository import (
    app_state,
    create_activity,
    delete_activity,
    get_summary,
    load_demo,
    reset_data,
    saved_history,
    saved_conversations,
    set_onboarded,
    set_summary,
    update_activity,
    upsert_profile,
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


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    migrations_ready = False

    def ensure_migrations() -> None:
        nonlocal migrations_ready
        if not migrations_ready:
            run_migrations(settings)
            migrations_ready = True

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        ensure_migrations()
        yield

    app = FastAPI(title="Fitness Tracker Coach API", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

    def get_db_session() -> Iterator[Session]:
        ensure_migrations()
        with Session(make_engine(settings.database_url)) as session:
            yield session

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/app-state", response_model=AppState)
    async def read_app_state(session: Session = Depends(get_db_session)) -> AppState:
        return app_state(session)

    @app.post("/api/onboarding/accept", response_model=AppState)
    async def accept_onboarding(session: Session = Depends(get_db_session)) -> AppState:
        return set_onboarded(session)

    @app.post("/api/session/logout", response_model=AppState)
    async def logout(session: Session = Depends(get_db_session)) -> AppState:
        return set_onboarded(session, onboarded=False)

    @app.put("/api/profile", response_model=Profile)
    async def save_profile(
        payload: Profile, session: Session = Depends(get_db_session)
    ) -> Profile:
        return upsert_profile(session, payload)

    @app.post("/api/activities", response_model=Activity)
    async def save_activity(
        payload: ActivityCreate, session: Session = Depends(get_db_session)
    ) -> Activity:
        return create_activity(session, payload)

    @app.patch("/api/activities/{activity_id}", response_model=Activity)
    async def patch_activity(
        activity_id: str,
        payload: ActivityUpdate,
        session: Session = Depends(get_db_session),
    ) -> Activity:
        activity = update_activity(session, activity_id, payload)
        if not activity:
            raise HTTPException(status_code=404, detail="Activity not found.")
        return activity

    @app.delete("/api/activities/{activity_id}", status_code=204)
    async def remove_activity(
        activity_id: str, session: Session = Depends(get_db_session)
    ) -> None:
        if not delete_activity(session, activity_id):
            raise HTTPException(status_code=404, detail="Activity not found.")

    @app.post("/api/demo/load", response_model=AppState)
    async def load_demo_data(session: Session = Depends(get_db_session)) -> AppState:
        return load_demo(session)

    @app.get("/api/export", response_model=ExportData)
    async def export_data(session: Session = Depends(get_db_session)) -> ExportData:
        return ExportData(
            state=app_state(session),
            coachHistory=saved_history(session, None),
            coachSummary=get_summary(session),
        )

    @app.delete("/api/data", response_model=AppState)
    async def delete_all_data(session: Session = Depends(get_db_session)) -> AppState:
        return reset_data(session)

    @app.get("/api/coach/history", response_model=list[ChatHistoryMessage])
    async def coach_history(
        session: Session = Depends(get_db_session),
    ) -> list[ChatHistoryMessage]:
        return saved_history(session)

    @app.get("/api/coach/conversations", response_model=list[CoachConversation])
    async def coach_conversations(
        session: Session = Depends(get_db_session),
    ) -> list[CoachConversation]:
        return saved_conversations(session)

    @app.get(
        "/api/coach/conversations/{conversation_id}",
        response_model=list[ChatHistoryMessage],
    )
    async def coach_conversation_history(
        conversation_id: str,
        session: Session = Depends(get_db_session),
    ) -> list[ChatHistoryMessage]:
        return saved_history(session, conversation_id)

    @app.post("/api/coach/stream")
    async def stream_coach(
        payload: CoachStreamRequest,
        service: CoachService = Depends(get_coach_service),
        session: Session = Depends(get_db_session),
    ) -> StreamingResponse:
        async def events() -> AsyncIterator[str]:
            last_output = None
            try:
                state = app_state(session)
                conversation_id = payload.conversation_id or "default"
                if not state.profile:
                    yield encode_sse(
                        CoachStreamEvent(
                            type="error",
                            message="Set up your profile before asking Coach.",
                        )
                    )
                    return
                request = CoachRequest(
                    profile=state.profile,
                    activities=state.activities,
                    history=saved_history(session, conversation_id)[-24:],
                    userMessage=payload.user_message,
                )
                async for output in service.stream_outputs(
                    request, memory_summary=get_summary(session)
                ):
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
                service.persist_successful_turn(
                    session,
                    payload.user_message,
                    last_output,
                    conversation_id,
                )
                yield encode_sse(CoachStreamEvent(type="final", output=last_output))
                try:
                    set_summary(
                        session,
                        await service.summarize_memory(
                            app_state(session),
                            saved_history(session, None),
                            get_summary(session),
                        ),
                    )
                except Exception:
                    return

        return StreamingResponse(events(), media_type="text/event-stream")

    @app.post("/api/coach/safety-check", response_model=SafetyStatus)
    async def safety_check(payload: SafetyCheckRequest) -> SafetyStatus:
        return post_check(payload.text)

    return app


app = create_app()
