from typing import Literal

from pydantic import BaseModel, Field


ActivityType = Literal[
    "running", "cycling", "strength", "yoga", "walking", "swimming", "sports"
]
FitnessLevel = Literal["beginner", "intermediate", "advanced"]
Goal = Literal["lose_weight", "build_strength", "build_endurance", "stay_active"]
Feeling = Literal["energised", "good", "okay", "tough", "drained"]
ChatRole = Literal["user", "coach"]


class Profile(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    age: int = Field(ge=13, le=100)
    level: FitnessLevel
    goal: Goal
    goal_detail: str | None = Field(default=None, max_length=240, alias="goalDetail")
    weekly_hours: float = Field(ge=0.5, le=40, alias="weeklyHours")


class Activity(BaseModel):
    id: str = Field(min_length=1, max_length=80)
    date: str = Field(min_length=8, max_length=32)
    type: ActivityType
    description: str = Field(max_length=240)
    duration: int = Field(ge=1, le=1440)
    intensity: int = Field(ge=1, le=10)
    feeling: Feeling


class ChatMessage(BaseModel):
    role: ChatRole
    content: str = Field(min_length=1, max_length=4000)


class CoachRequest(BaseModel):
    profile: Profile
    activities: list[Activity] = Field(default_factory=list, max_length=120)
    history: list[ChatMessage] = Field(default_factory=list, max_length=24)
    user_message: str = Field(min_length=1, max_length=1200, alias="userMessage")
    conversation_id: str | None = Field(
        default=None, max_length=64, alias="conversationId"
    )


class SafetyStatus(BaseModel):
    safe: bool = True
    reason: str | None = None


class CoachPlan(BaseModel):
    focus: str = Field(min_length=1, max_length=160)
    next_steps: list[str] = Field(default_factory=list, min_length=1, max_length=4)
    cautions: list[str] = Field(default_factory=list, max_length=3)


class CoachOutput(BaseModel):
    reply: str = Field(min_length=1, max_length=5000)
    plan: CoachPlan
    chips: list[str] = Field(default_factory=list, min_length=1, max_length=4)
    safety: SafetyStatus = Field(default_factory=SafetyStatus)


class CoachStreamEvent(BaseModel):
    type: Literal["partial", "final", "error", "text"]
    output: CoachOutput | None = None
    message: str | None = None
    delta: str | None = None


class TextDelta(BaseModel):
    delta: str


class SafetyCheckRequest(BaseModel):
    text: str = Field(min_length=1, max_length=5000)


class ConversationCreate(BaseModel):
    title: str | None = Field(default=None, max_length=200)


class ConversationOut(BaseModel):
    id: str
    title: str | None
    created_at: str = Field(alias="createdAt")
    updated_at: str = Field(alias="updatedAt")

    model_config = {"populate_by_name": True}


class MessageCreate(BaseModel):
    role: ChatRole
    content: str = Field(min_length=1, max_length=4000)


class MessageOut(BaseModel):
    id: str
    conversation_id: str = Field(alias="conversationId")
    role: ChatRole
    content: str
    created_at: str = Field(alias="createdAt")

    model_config = {"populate_by_name": True}
