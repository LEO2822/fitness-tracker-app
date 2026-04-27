import json
from uuid import uuid4

from sqlmodel import Session, select

from coach_backend.db_models import (
    ActivityRecord,
    AppMetaRecord,
    CoachMessageRecord,
    ProfileRecord,
    utc_now_iso,
)
from coach_backend.models import (
    Activity,
    ActivityCreate,
    ActivityUpdate,
    AppState,
    CoachConversation,
    ChatHistoryMessage,
    CoachOutput,
    Profile,
)

DEFAULT_CONVERSATION_ID = "default"

SEED_PROFILE = Profile(
    name="Alex",
    age=31,
    level="intermediate",
    goal="build_endurance",
    weeklyHours=6,
)

SEED_ACTIVITIES: list[ActivityCreate] = [
    ActivityCreate(
        date="2026-04-27T12:00:00.000Z",
        type="running",
        description="Easy 5K — felt smooth at conversational pace.",
        duration=32,
        intensity=2,
        feeling="good",
    ),
    ActivityCreate(
        date="2026-04-26T12:00:00.000Z",
        type="strength",
        description="Push day — bench 4x8, OHP, dips, triceps.",
        duration=55,
        intensity=3,
        feeling="good",
    ),
    ActivityCreate(
        date="2026-04-25T12:00:00.000Z",
        type="yoga",
        description="Yin recovery class, lots of hip openers.",
        duration=45,
        intensity=1,
        feeling="energised",
    ),
]


def new_id() -> str:
    return str(uuid4())


def get_meta(session: Session) -> AppMetaRecord:
    meta = session.get(AppMetaRecord, "app")
    if meta:
        return meta
    meta = AppMetaRecord()
    session.add(meta)
    session.commit()
    session.refresh(meta)
    return meta


def profile_from_record(record: ProfileRecord | None) -> Profile | None:
    if not record:
        return None
    return Profile(
        name=record.name,
        age=record.age,
        level=record.level,  # type: ignore[arg-type]
        goal=record.goal,  # type: ignore[arg-type]
        goalDetail=record.goal_detail,
        weeklyHours=record.weekly_hours,
    )


def activity_from_record(record: ActivityRecord) -> Activity:
    return Activity(
        id=record.id,
        date=record.date,
        type=record.type,  # type: ignore[arg-type]
        description=record.description,
        duration=record.duration,
        intensity=record.intensity,
        feeling=record.feeling,  # type: ignore[arg-type]
    )


def app_state(session: Session) -> AppState:
    meta = get_meta(session)
    profile = session.exec(select(ProfileRecord)).first()
    activities = session.exec(
        select(ActivityRecord).order_by(ActivityRecord.date.desc())
    ).all()
    return AppState(
        onboarded=meta.onboarded,
        profile=profile_from_record(profile),
        activities=[activity_from_record(activity) for activity in activities],
        seeded=meta.seeded,
    )


def set_onboarded(session: Session, onboarded: bool = True) -> AppState:
    meta = get_meta(session)
    meta.onboarded = onboarded
    meta.updated_at = utc_now_iso()
    session.add(meta)
    session.commit()
    return app_state(session)


def upsert_profile(session: Session, profile: Profile) -> Profile:
    existing = session.exec(select(ProfileRecord)).first()
    data = profile.model_dump()
    if existing:
        existing.name = data["name"]
        existing.age = data["age"]
        existing.level = data["level"]
        existing.goal = data["goal"]
        existing.goal_detail = data["goal_detail"]
        existing.weekly_hours = data["weekly_hours"]
        existing.updated_at = utc_now_iso()
        record = existing
    else:
        record = ProfileRecord(id=new_id(), **data)
    session.add(record)
    session.commit()
    session.refresh(record)
    return profile_from_record(record) or profile


def create_activity(session: Session, activity: ActivityCreate) -> Activity:
    record = ActivityRecord(id=new_id(), **activity.model_dump())
    session.add(record)
    session.commit()
    session.refresh(record)
    return activity_from_record(record)


def update_activity(
    session: Session, activity_id: str, patch: ActivityUpdate
) -> Activity | None:
    record = session.get(ActivityRecord, activity_id)
    if not record:
        return None
    for key, value in patch.model_dump(exclude_unset=True).items():
        setattr(record, key, value)
    record.updated_at = utc_now_iso()
    session.add(record)
    session.commit()
    session.refresh(record)
    return activity_from_record(record)


def delete_activity(session: Session, activity_id: str) -> bool:
    record = session.get(ActivityRecord, activity_id)
    if not record:
        return False
    session.delete(record)
    session.commit()
    return True


def reset_data(session: Session) -> AppState:
    for model in (CoachMessageRecord, ActivityRecord, ProfileRecord, AppMetaRecord):
        for record in session.exec(select(model)).all():
            session.delete(record)
    session.commit()
    return app_state(session)


def load_demo(session: Session) -> AppState:
    if session.exec(select(ProfileRecord)).first() is None:
        upsert_profile(session, SEED_PROFILE)
    for record in session.exec(select(ActivityRecord)).all():
        session.delete(record)
    for activity in SEED_ACTIVITIES:
        session.add(ActivityRecord(id=new_id(), **activity.model_dump()))
    meta = get_meta(session)
    meta.seeded = True
    meta.updated_at = utc_now_iso()
    session.add(meta)
    session.commit()
    return app_state(session)


def saved_history(
    session: Session, conversation_id: str | None = DEFAULT_CONVERSATION_ID
) -> list[ChatHistoryMessage]:
    statement = select(CoachMessageRecord).order_by(CoachMessageRecord.created_at)
    if conversation_id is not None:
        statement = statement.where(
            CoachMessageRecord.conversation_id == conversation_id
        )
    records = session.exec(statement).all()
    return [history_from_record(record) for record in records]


def saved_conversations(session: Session) -> list[CoachConversation]:
    records = session.exec(
        select(CoachMessageRecord).order_by(CoachMessageRecord.created_at)
    ).all()
    conversations: dict[str, dict[str, str | int]] = {}
    for record in records:
        current = conversations.setdefault(
            record.conversation_id,
            {
                "id": record.conversation_id,
                "title": "New chat",
                "updatedAt": record.created_at,
                "messageCount": 0,
            },
        )
        current["messageCount"] = int(current["messageCount"]) + 1
        current["updatedAt"] = record.created_at
        if record.role == "user" and current["title"] == "New chat":
            current["title"] = record.content[:64] or "New chat"
    return [
        CoachConversation.model_validate(conversation)
        for conversation in sorted(
            conversations.values(),
            key=lambda conversation: str(conversation["updatedAt"]),
            reverse=True,
        )
    ]


def history_from_record(record: CoachMessageRecord) -> ChatHistoryMessage:
    plan = json.loads(record.plan_json) if record.plan_json else None
    chips = json.loads(record.chips_json) if record.chips_json else None
    safety = json.loads(record.safety_json) if record.safety_json else None
    return ChatHistoryMessage(
        id=record.id,
        conversationId=record.conversation_id,
        role=record.role,  # type: ignore[arg-type]
        content=record.content,
        plan=plan,
        chips=chips,
        safety=safety,
    )


def save_successful_turn(
    session: Session,
    user_message: str,
    output: CoachOutput,
    conversation_id: str = DEFAULT_CONVERSATION_ID,
) -> list[ChatHistoryMessage]:
    turn_id = new_id()
    session.add(
        CoachMessageRecord(
            id=new_id(),
            conversation_id=conversation_id,
            turn_id=turn_id,
            role="user",
            content=user_message,
        )
    )
    session.add(
        CoachMessageRecord(
            id=new_id(),
            conversation_id=conversation_id,
            turn_id=turn_id,
            role="coach",
            content=output.reply,
            plan_json=output.plan.model_dump_json(),
            chips_json=json.dumps(output.chips),
            safety_json=output.safety.model_dump_json(),
        )
    )
    session.commit()
    return saved_history(session, conversation_id)


def get_summary(session: Session) -> str:
    return get_meta(session).coach_summary


def set_summary(session: Session, summary: str) -> None:
    meta = get_meta(session)
    meta.coach_summary = summary
    meta.updated_at = utc_now_iso()
    session.add(meta)
    session.commit()
