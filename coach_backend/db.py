"""Async SQLAlchemy + alembic plumbing for the coach backend.

The runtime engine speaks `sqlite+aiosqlite`, but alembic itself drives
migrations synchronously, so :func:`run_migrations` swaps the driver before
handing the URL to alembic.command.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

REPO_ROOT = Path(__file__).resolve().parent.parent
ALEMBIC_INI = REPO_ROOT / "alembic.ini"


class Base(DeclarativeBase):
    """Declarative base for all coach-backend ORM models."""


def to_sync_url(db_url: str) -> str:
    """Strip the async driver so alembic's sync command runner can use it."""
    return db_url.replace("+aiosqlite", "")


def alembic_config(db_url: str) -> Config:
    cfg = Config(str(ALEMBIC_INI))
    cfg.set_main_option("script_location", str(REPO_ROOT / "alembic"))
    cfg.set_main_option("sqlalchemy.url", to_sync_url(db_url))
    return cfg


def run_migrations(db_url: str) -> None:
    """Upgrade the target database to alembic head."""
    command.upgrade(alembic_config(db_url), "head")


def make_engine(db_url: str) -> AsyncEngine:
    return create_async_engine(db_url, future=True)


def make_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def init_engine(db_url: str) -> AsyncEngine:
    global _engine, _session_factory
    _engine = make_engine(db_url)
    _session_factory = make_session_factory(_engine)
    return _engine


def get_engine() -> AsyncEngine:
    if _engine is None:
        raise RuntimeError("Database engine not initialised. Call init_engine() first.")
    return _engine


async def dispose_engine() -> None:
    global _engine, _session_factory
    if _engine is not None:
        await _engine.dispose()
    _engine = None
    _session_factory = None


async def get_session() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency yielding a session scoped to the request."""
    if _session_factory is None:
        raise RuntimeError("Database engine not initialised. Call init_engine() first.")
    async with _session_factory() as session:
        yield session


async def get_session_or_none() -> AsyncIterator[AsyncSession | None]:
    """Same as :func:`get_session` but yields ``None`` instead of raising
    when the engine has not been initialised.

    Useful for endpoints whose persistence is opt-in (e.g. the streaming
    coach endpoint, which only writes when the client supplies a
    ``conversationId``).
    """
    if _session_factory is None:
        yield None
        return
    async with _session_factory() as session:
        yield session
