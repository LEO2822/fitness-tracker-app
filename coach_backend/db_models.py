from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class AppMetaRecord(SQLModel, table=True):
    id: str = Field(default="app", primary_key=True)
    onboarded: bool = False
    seeded: bool = False
    coach_summary: str = ""
    created_at: str = Field(default_factory=utc_now_iso)
    updated_at: str = Field(default_factory=utc_now_iso)


class ProfileRecord(SQLModel, table=True):
    id: str = Field(primary_key=True)
    name: str
    age: int
    level: str
    goal: str
    goal_detail: str | None = None
    weekly_hours: float
    created_at: str = Field(default_factory=utc_now_iso)
    updated_at: str = Field(default_factory=utc_now_iso)


class ActivityRecord(SQLModel, table=True):
    id: str = Field(primary_key=True)
    date: str
    type: str
    description: str
    duration: int
    intensity: int
    feeling: str
    created_at: str = Field(default_factory=utc_now_iso)
    updated_at: str = Field(default_factory=utc_now_iso)


class CoachMessageRecord(SQLModel, table=True):
    id: str = Field(primary_key=True)
    conversation_id: str = Field(default="default", index=True)
    turn_id: str = Field(index=True)
    role: str
    content: str
    plan_json: str | None = None
    chips_json: str | None = None
    safety_json: str | None = None
    created_at: str = Field(default_factory=utc_now_iso, index=True)
