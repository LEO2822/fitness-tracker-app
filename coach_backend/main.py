import asyncio
import json
from collections.abc import AsyncIterator
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from coach_backend import repositories
from coach_backend.db import get_session, get_session_or_none
from coach_backend.db_models import Conversation, Message
from coach_backend.models import (
    ChatRole,
    CoachOutput,
    CoachRequest,
    CoachStreamEvent,
    ConversationCreate,
    ConversationOut,
    MessageCreate,
    MessageOut,
    SafetyCheckRequest,
    SafetyStatus,
    TextDelta,
)
from coach_backend.safety import post_check
from coach_backend.service import CoachService, MissingGeminiApiKey
from coach_backend.settings import Settings, get_settings


def _to_conversation_out(row: Conversation) -> ConversationOut:
    return ConversationOut(
        id=row.id,
        title=row.title,
        createdAt=row.created_at.isoformat(),
        updatedAt=row.updated_at.isoformat(),
    )


def _to_message_out(row: Message) -> MessageOut:
    role: ChatRole = "user" if row.role == "user" else "coach"
    return MessageOut(
        id=row.id,
        conversationId=row.conversation_id,
        role=role,
        content=row.content,
        createdAt=row.created_at.isoformat(),
    )


async def _probe_db() -> str:
    """Return ``ready`` if a SELECT 1 succeeds, ``down`` otherwise."""
    from sqlalchemy import text

    from coach_backend.db import get_engine

    try:
        engine = get_engine()
    except RuntimeError:
        return "down"

    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return "ready"
    except Exception:
        return "down"


def encode_sse(event: CoachStreamEvent) -> str:
    payload = event.model_dump(mode="json", by_alias=True, exclude_none=True)
    return (
        f"event: {event.type}\ndata: {json.dumps(payload, separators=(',', ':'))}\n\n"
    )


def get_coach_service(settings: Settings = Depends(get_settings)) -> CoachService:
    return CoachService(settings)


def create_app() -> FastAPI:
    settings = get_settings()

    from contextlib import asynccontextmanager
    from pathlib import Path

    from coach_backend.db import dispose_engine, init_engine, run_migrations

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        url = settings.database_url
        if url.startswith("sqlite"):
            db_path = url.split(":///", 1)[-1]
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        run_migrations(url)
        init_engine(url)
        try:
            yield
        finally:
            await dispose_engine()

    app = FastAPI(title="Fitness Tracker Coach API", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {
            "status": "ok",
            "db": await _probe_db(),
            "ts": datetime.now(timezone.utc).isoformat(),
        }

    @app.post("/api/coach/stream")
    async def stream_coach(
        payload: CoachRequest,
        request: Request,
        service: CoachService = Depends(get_coach_service),
        session: AsyncSession | None = Depends(get_session_or_none),
    ) -> StreamingResponse:
        persist = payload.conversation_id is not None and session is not None
        if persist and session is not None and payload.conversation_id is not None:
            convo = await repositories.get_conversation(
                session, payload.conversation_id
            )
            if convo is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Conversation not found",
                )
            await repositories.append_message(
                session,
                conversation_id=payload.conversation_id,
                role="user",
                content=payload.user_message,
            )

        async def events() -> AsyncIterator[str]:
            last_output: CoachOutput | None = None
            text_buf: list[str] = []
            inner = service.stream_outputs(payload)
            try:
                try:
                    async for item in inner:
                        if await request.is_disconnected():
                            return
                        if isinstance(item, TextDelta):
                            text_buf.append(item.delta)
                            yield encode_sse(
                                CoachStreamEvent(type="text", delta=item.delta)
                            )
                        else:
                            last_output = item
                            yield encode_sse(
                                CoachStreamEvent(type="partial", output=item)
                            )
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

                if last_output is not None and not await request.is_disconnected():
                    yield encode_sse(CoachStreamEvent(type="final", output=last_output))
                    if (
                        persist
                        and session is not None
                        and payload.conversation_id is not None
                    ):
                        accumulated = "".join(text_buf).strip() or last_output.reply
                        await repositories.append_message(
                            session,
                            conversation_id=payload.conversation_id,
                            role="coach",
                            content=accumulated,
                        )
                        existing = await repositories.get_conversation(
                            session, payload.conversation_id
                        )
                        if existing is not None and not existing.title:
                            try:
                                title = await service.generate_title(
                                    payload.user_message, accumulated
                                )
                            except Exception:
                                title = None
                            if title:
                                await repositories.set_conversation_title(
                                    session, payload.conversation_id, title
                                )
            finally:
                await inner.aclose()

        return StreamingResponse(events(), media_type="text/event-stream")

    @app.post("/api/coach/safety-check", response_model=SafetyStatus)
    async def safety_check(payload: SafetyCheckRequest) -> SafetyStatus:
        return await asyncio.to_thread(post_check, payload.text)

    @app.post(
        "/api/conversations",
        response_model=ConversationOut,
        status_code=status.HTTP_201_CREATED,
    )
    async def create_conversation(
        payload: ConversationCreate,
        session: AsyncSession = Depends(get_session),
    ) -> ConversationOut:
        row = await repositories.create_conversation(session, title=payload.title)
        return _to_conversation_out(row)

    @app.get("/api/conversations", response_model=list[ConversationOut])
    async def list_conversations(
        limit: int = 50,
        offset: int = 0,
        session: AsyncSession = Depends(get_session),
    ) -> list[ConversationOut]:
        rows = await repositories.list_conversations(
            session,
            limit=max(1, min(limit, 200)),
            offset=max(0, offset),
        )
        return [_to_conversation_out(r) for r in rows]

    @app.post(
        "/api/conversations/{conversation_id}/messages",
        response_model=MessageOut,
        status_code=status.HTTP_201_CREATED,
    )
    async def append_message(
        conversation_id: str,
        payload: MessageCreate,
        session: AsyncSession = Depends(get_session),
    ) -> MessageOut:
        convo = await repositories.get_conversation(session, conversation_id)
        if convo is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found",
            )
        row = await repositories.append_message(
            session,
            conversation_id=conversation_id,
            role=payload.role,
            content=payload.content,
        )
        return _to_message_out(row)

    @app.get(
        "/api/conversations/{conversation_id}/messages",
        response_model=list[MessageOut],
    )
    async def list_messages(
        conversation_id: str,
        limit: int = 50,
        offset: int = 0,
        session: AsyncSession = Depends(get_session),
    ) -> list[MessageOut]:
        convo = await repositories.get_conversation(session, conversation_id)
        if convo is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found",
            )
        rows = await repositories.list_messages(
            session,
            conversation_id=conversation_id,
            limit=max(1, min(limit, 200)),
            offset=max(0, offset),
        )
        return [_to_message_out(r) for r in rows]

    return app


app = create_app()
