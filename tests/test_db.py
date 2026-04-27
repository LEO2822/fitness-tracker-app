from pathlib import Path

import pytest
from sqlalchemy import inspect
from sqlalchemy.ext.asyncio import create_async_engine

from coach_backend.db import run_migrations


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.anyio
async def test_alembic_upgrade_creates_conversation_and_message_tables(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "coach.db"
    db_url = f"sqlite+aiosqlite:///{db_path}"

    run_migrations(db_url)

    engine = create_async_engine(db_url)
    try:
        async with engine.connect() as conn:
            tables = await conn.run_sync(lambda c: inspect(c).get_table_names())
    finally:
        await engine.dispose()

    assert "conversations" in tables
    assert "messages" in tables


@pytest.mark.anyio
async def test_messages_table_indexes_conversation_and_created_at(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "coach.db"
    db_url = f"sqlite+aiosqlite:///{db_path}"

    run_migrations(db_url)

    engine = create_async_engine(db_url)
    try:
        async with engine.connect() as conn:
            indexes = await conn.run_sync(lambda c: inspect(c).get_indexes("messages"))
    finally:
        await engine.dispose()

    indexed_columns = {tuple(ix["column_names"]) for ix in indexes}
    assert any(
        "conversation_id" in cols and "created_at" in cols for cols in indexed_columns
    )
