from pathlib import Path
from uuid import UUID

from fastapi.testclient import TestClient

from coach_backend.main import create_app
from coach_backend.settings import Settings


def test_profile_and_activity_persist_through_public_api(tmp_path: Path) -> None:
    settings = Settings(database_url=f"sqlite:///{tmp_path / 'app.db'}")
    with TestClient(create_app(settings)) as client:
        profile_response = client.put(
            "/api/profile",
            json={
                "name": "Asha",
                "age": 31,
                "level": "intermediate",
                "goal": "build_endurance",
                "goalDetail": "Run stronger without losing strength work.",
                "weeklyHours": 4,
            },
        )
        activity_response = client.post(
            "/api/activities",
            json={
                "date": "2026-04-27T12:00:00.000Z",
                "type": "running",
                "description": "Easy run",
                "duration": 35,
                "intensity": 4,
                "feeling": "good",
            },
        )

    assert profile_response.status_code == 200
    assert activity_response.status_code == 200
    activity_id = activity_response.json()["id"]

    with TestClient(create_app(settings)) as client:
        response = client.get("/api/app-state")

    assert response.status_code == 200
    assert response.json() == {
        "onboarded": False,
        "profile": {
            "name": "Asha",
            "age": 31,
            "level": "intermediate",
            "goal": "build_endurance",
            "goalDetail": "Run stronger without losing strength work.",
            "weeklyHours": 4.0,
        },
        "activities": [
            {
                "id": activity_id,
                "date": "2026-04-27T12:00:00.000Z",
                "type": "running",
                "description": "Easy run",
                "duration": 35,
                "intensity": 4,
                "feeling": "good",
            }
        ],
        "seeded": False,
    }


def test_onboarding_demo_export_and_reset_use_sqlite_state(tmp_path: Path) -> None:
    settings = Settings(database_url=f"sqlite:///{tmp_path / 'app.db'}")
    with TestClient(create_app(settings)) as client:
        onboarded = client.post("/api/onboarding/accept")
        demo = client.post("/api/demo/load")
        exported = client.get("/api/export")
        reset = client.delete("/api/data")

    assert onboarded.status_code == 200
    assert onboarded.json()["onboarded"] is True
    assert demo.status_code == 200
    assert demo.json()["seeded"] is True
    assert demo.json()["profile"]["name"] == "Alex"
    assert len(demo.json()["activities"]) == 3
    assert exported.status_code == 200
    assert exported.json()["state"]["seeded"] is True
    assert exported.json()["coachHistory"] == []
    assert exported.json()["coachSummary"] == ""
    assert reset.status_code == 200
    assert reset.json() == {
        "onboarded": False,
        "profile": None,
        "activities": [],
        "seeded": False,
    }


def test_activity_ids_are_backend_generated_uuids_and_validation_is_authoritative(
    tmp_path: Path,
) -> None:
    settings = Settings(database_url=f"sqlite:///{tmp_path / 'app.db'}")
    with TestClient(create_app(settings)) as client:
        rejected = client.post(
            "/api/activities",
            json={
                "id": "client-id",
                "date": "2026-04-27T12:00:00.000Z",
                "type": "running",
                "description": "Too long",
                "duration": 481,
                "intensity": 4,
                "feeling": "good",
            },
        )
        accepted = client.post(
            "/api/activities",
            json={
                "id": "client-id",
                "date": "2026-04-27T12:00:00.000Z",
                "type": "running",
                "description": "Easy run",
                "duration": 35,
                "intensity": 4,
                "feeling": "good",
            },
        )

    assert rejected.status_code == 422
    assert accepted.status_code == 200
    generated_id = accepted.json()["id"]
    assert generated_id != "client-id"
    assert str(UUID(generated_id)) == generated_id
