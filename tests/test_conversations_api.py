import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine


@pytest.mark.anyio
async def test_create_conversation_persists_row(
    app_client: httpx.AsyncClient, db_url: str
) -> None:
    response = await app_client.post(
        "/api/conversations", json={"title": "Marathon prep"}
    )

    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Marathon prep"
    assert isinstance(body["id"], str) and len(body["id"]) >= 8
    assert "createdAt" in body and "updatedAt" in body

    from coach_backend.db_models import Conversation

    engine = create_async_engine(db_url)
    factory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    try:
        async with factory() as s:
            row = (
                await s.execute(
                    select(Conversation).where(Conversation.id == body["id"])
                )
            ).scalar_one()
            assert row.title == "Marathon prep"
    finally:
        await engine.dispose()


@pytest.mark.anyio
async def test_create_conversation_allows_null_title(
    app_client: httpx.AsyncClient,
) -> None:
    response = await app_client.post("/api/conversations", json={})

    assert response.status_code == 201
    body = response.json()
    assert body["title"] is None


@pytest.mark.anyio
async def test_append_message_to_conversation_persists(
    app_client: httpx.AsyncClient,
) -> None:
    create = await app_client.post("/api/conversations", json={"title": "Q&A"})
    convo_id = create.json()["id"]

    user_msg = await app_client.post(
        f"/api/conversations/{convo_id}/messages",
        json={"role": "user", "content": "How should I structure tomorrow?"},
    )
    assert user_msg.status_code == 201
    assert user_msg.json()["role"] == "user"
    assert user_msg.json()["conversationId"] == convo_id

    coach_msg = await app_client.post(
        f"/api/conversations/{convo_id}/messages",
        json={"role": "coach", "content": "Easy 30-minute aerobic run."},
    )
    assert coach_msg.status_code == 201
    assert coach_msg.json()["role"] == "coach"


@pytest.mark.anyio
async def test_append_message_to_unknown_conversation_returns_404(
    app_client: httpx.AsyncClient,
) -> None:
    response = await app_client.post(
        "/api/conversations/does-not-exist/messages",
        json={"role": "user", "content": "hi"},
    )
    assert response.status_code == 404


@pytest.mark.anyio
async def test_list_messages_returns_chronological_history(
    app_client: httpx.AsyncClient,
) -> None:
    create = await app_client.post("/api/conversations", json={})
    convo_id = create.json()["id"]

    contents = ["first", "second", "third"]
    for c in contents:
        await app_client.post(
            f"/api/conversations/{convo_id}/messages",
            json={"role": "user", "content": c},
        )

    response = await app_client.get(f"/api/conversations/{convo_id}/messages")
    assert response.status_code == 200
    body = response.json()
    assert [m["content"] for m in body] == contents


@pytest.mark.anyio
async def test_list_messages_paginates(app_client: httpx.AsyncClient) -> None:
    create = await app_client.post("/api/conversations", json={})
    convo_id = create.json()["id"]
    for i in range(5):
        await app_client.post(
            f"/api/conversations/{convo_id}/messages",
            json={"role": "user", "content": f"m{i}"},
        )

    page = await app_client.get(
        f"/api/conversations/{convo_id}/messages",
        params={"limit": 2, "offset": 2},
    )
    assert page.status_code == 200
    body = page.json()
    assert [m["content"] for m in body] == ["m2", "m3"]


@pytest.mark.anyio
async def test_list_messages_unknown_conversation_returns_404(
    app_client: httpx.AsyncClient,
) -> None:
    response = await app_client.get("/api/conversations/missing/messages")
    assert response.status_code == 404


@pytest.mark.anyio
async def test_list_conversations_returns_most_recently_updated_first(
    app_client: httpx.AsyncClient,
) -> None:
    a = await app_client.post("/api/conversations", json={"title": "Older"})
    b = await app_client.post("/api/conversations", json={"title": "Middle"})
    c = await app_client.post("/api/conversations", json={"title": "Newest"})

    response = await app_client.get("/api/conversations")
    assert response.status_code == 200
    body = response.json()
    titles = [conv["title"] for conv in body]
    ids = [conv["id"] for conv in body]
    assert titles[:3] == ["Newest", "Middle", "Older"]
    assert ids[:3] == [c.json()["id"], b.json()["id"], a.json()["id"]]


@pytest.mark.anyio
async def test_list_conversations_paginates(app_client: httpx.AsyncClient) -> None:
    for i in range(5):
        await app_client.post("/api/conversations", json={"title": f"c{i}"})
    response = await app_client.get(
        "/api/conversations", params={"limit": 2, "offset": 1}
    )
    body = response.json()
    assert len(body) == 2
    assert [c["title"] for c in body] == ["c3", "c2"]
