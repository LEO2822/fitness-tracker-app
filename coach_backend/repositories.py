"""Persistence layer for conversations and messages.

Functions take an explicit :class:`AsyncSession` so the FastAPI dependency
graph stays composable and tests can drive the repo directly without going
through HTTP when needed.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Sequence
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from coach_backend.db_models import Conversation, Message


def _now() -> datetime:
    return datetime.now(timezone.utc)


async def create_conversation(
    session: AsyncSession, *, title: str | None
) -> Conversation:
    convo = Conversation(
        id=uuid4().hex,
        title=title,
        created_at=_now(),
        updated_at=_now(),
    )
    session.add(convo)
    await session.commit()
    await session.refresh(convo)
    return convo


async def get_conversation(
    session: AsyncSession, conversation_id: str
) -> Conversation | None:
    return (
        await session.execute(
            select(Conversation).where(Conversation.id == conversation_id)
        )
    ).scalar_one_or_none()


async def append_message(
    session: AsyncSession,
    *,
    conversation_id: str,
    role: str,
    content: str,
) -> Message:
    msg = Message(
        id=uuid4().hex,
        conversation_id=conversation_id,
        role=role,
        content=content,
        created_at=_now(),
    )
    session.add(msg)
    convo = await get_conversation(session, conversation_id)
    if convo is not None:
        convo.updated_at = _now()
    await session.commit()
    await session.refresh(msg)
    return msg


async def list_messages(
    session: AsyncSession,
    *,
    conversation_id: str,
    limit: int = 50,
    offset: int = 0,
) -> Sequence[Message]:
    result = await session.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc(), Message.id.asc())
        .limit(limit)
        .offset(offset)
    )
    return result.scalars().all()


async def list_conversations(
    session: AsyncSession, *, limit: int = 50, offset: int = 0
) -> Sequence[Conversation]:
    result = await session.execute(
        select(Conversation)
        .order_by(Conversation.updated_at.desc(), Conversation.id.asc())
        .limit(limit)
        .offset(offset)
    )
    return result.scalars().all()


async def set_conversation_title(
    session: AsyncSession, conversation_id: str, title: str
) -> Conversation | None:
    convo = await get_conversation(session, conversation_id)
    if convo is None:
        return None
    convo.title = title
    convo.updated_at = _now()
    await session.commit()
    await session.refresh(convo)
    return convo
