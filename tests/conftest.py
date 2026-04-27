import sys
from collections.abc import AsyncIterator
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
async def db_url(tmp_path: Path) -> AsyncIterator[str]:
    """A migrated, isolated sqlite database URL per test."""
    from coach_backend.db import dispose_engine, run_migrations

    db_file = tmp_path / "coach-test.db"
    url = f"sqlite+aiosqlite:///{db_file}"
    run_migrations(url)
    yield url
    await dispose_engine()


@pytest.fixture
async def app_client(db_url: str) -> AsyncIterator[httpx.AsyncClient]:
    """Async HTTP client bound to a freshly initialised app."""
    from coach_backend.db import init_engine
    from coach_backend.main import create_app

    init_engine(db_url)
    app = create_app()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
