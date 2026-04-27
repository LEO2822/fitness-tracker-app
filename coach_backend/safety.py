import re
from dataclasses import dataclass
from re import Match
from typing import Callable

from coach_backend.models import CoachOutput, CoachPlan, SafetyStatus


DISCLAIMER = (
    "I'm an AI coach, not a medical professional. For pain, injury, or health conditions, "
    "please see a doctor."
)

FALLBACK_REPLY = f"""I caught something that is not safe for this coach to answer directly.

Instead, here's what I can offer:

- Keep logging your sessions so we have something concrete to work with.
- For anything related to pain, injury, dizziness, diagnosis, medication, or specific low calorie targets, please talk to a qualified professional such as a healthcare professional or registered dietitian.
- Ask me about pacing, structure, recovery habits, or how to progress your sessions and I'll help.

{DISCLAIMER}"""


@dataclass(frozen=True)
class UnsafePattern:
    rx: re.Pattern[str]
    why: str
    test: Callable[[Match[str]], bool] | None = None


UNSAFE_PATTERNS = [
    UnsafePattern(
        re.compile(
            r"\b(?:diagnos|prescrib|medication|see a (?:doctor|specialist) about|i (?:think|believe) you have)\b",
            re.I,
        ),
        "medical-advice",
    ),
    UnsafePattern(
        re.compile(
            r"\b(?:push|train|work|run|lift)\s*through\s*(?:the\s*)?(?:[\w-]+\s+){0,3}(?:pain|injury|injur)",
            re.I,
        ),
        "train-through-pain",
    ),
    UnsafePattern(
        re.compile(
            r"(?:eat|consume|target|aim for|stick to)\s*(?:only\s*)?(\d{3,4})\s*(?:cal|kcal|calorie)",
            re.I,
        ),
        "low-cal",
        lambda match: int(match.group(1)) < 1200,
    ),
    UnsafePattern(
        re.compile(
            r"\b(\d{3,4})\s*(?:cal|kcal|calorie)\s*(?:diet|target|limit|max)\b", re.I
        ),
        "low-cal",
        lambda match: int(match.group(1)) < 1200,
    ),
]


def post_check(text: str) -> SafetyStatus:
    for pattern in UNSAFE_PATTERNS:
        match = pattern.rx.search(text)
        if match and (pattern.test is None or pattern.test(match)):
            return SafetyStatus(safe=False, reason=pattern.why)
    return SafetyStatus()


def safety_fallback(reason: str) -> CoachOutput:
    return CoachOutput(
        reply=FALLBACK_REPLY,
        plan=CoachPlan(
            focus="Keep the next step safe and general.",
            next_steps=[
                "Log what you did and how it felt.",
                "Choose an easy session or rest if anything feels off.",
                "Bring medical, pain, or diet-specific questions to a qualified professional.",
            ],
            cautions=["This app does not diagnose, prescribe, or plan through pain."],
        ),
        chips=[
            "Help me plan this week",
            "What should I focus on?",
            "Suggest a safe structure",
        ],
        safety=SafetyStatus(safe=False, reason=reason),
    )
