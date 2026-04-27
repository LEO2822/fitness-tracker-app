from collections.abc import AsyncIterator

from pydantic_ai import Agent, NativeOutput
from pydantic_ai.models.google import GoogleModel
from pydantic_ai.providers.google import GoogleProvider
from sqlmodel import Session

from coach_backend.models import (
    AppState,
    ChatHistoryMessage,
    CoachMemorySummary,
    CoachOutput,
    CoachRequest,
)
from coach_backend.repository import save_successful_turn
from coach_backend.safety import DISCLAIMER, post_check, safety_fallback
from coach_backend.settings import Settings


class MissingGeminiApiKey(RuntimeError):
    pass


SYSTEM_PROMPT = f"""You are a careful fitness coaching assistant.

Return only the structured output requested by the application.

Rules:
- Give practical fitness coaching about pacing, weekly structure, intensity, consistency, and recovery.
- Do not diagnose, prescribe medication, provide medical treatment, or encourage training through pain.
- Do not recommend calorie targets under 1200/day.
- Include this disclaimer in the markdown reply when relevant: {DISCLAIMER}
- Keep the plan compact enough for a narrow side panel.
"""


class CoachService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def stream_outputs(
        self, request: CoachRequest, memory_summary: str = ""
    ) -> AsyncIterator[CoachOutput]:
        input_safety = post_check(request.user_message)
        if not input_safety.safe:
            yield safety_fallback(input_safety.reason or "unsafe-request")
            return

        if not self.settings.gemini_api_key:
            raise MissingGeminiApiKey("GEMINI_API_KEY is not configured in local .env.")

        last_error: Exception | None = None
        for model_name in self._candidate_models():
            yielded = False
            try:
                async for output in self._stream_model_outputs(
                    model_name, request, memory_summary
                ):
                    yielded = True
                    output_safety = post_check(output.reply)
                    if not output_safety.safe:
                        yield safety_fallback(output_safety.reason or "unsafe-response")
                        return
                    yield output
                return
            except Exception as exc:
                if yielded:
                    raise
                last_error = exc
        if last_error:
            raise last_error

    def persist_successful_turn(
        self,
        session: Session,
        user_message: str,
        output: CoachOutput,
        conversation_id: str = "default",
    ) -> list[ChatHistoryMessage]:
        return save_successful_turn(session, user_message, output, conversation_id)

    async def summarize_memory(
        self,
        state: AppState,
        history: list[ChatHistoryMessage],
        previous_summary: str = "",
    ) -> str:
        if not self.settings.gemini_api_key:
            return previous_summary

        model = GoogleModel(
            self.settings.gemini_model,
            provider=GoogleProvider(api_key=self.settings.gemini_api_key),
        )
        agent = Agent(
            model,
            output_type=CoachMemorySummary,
            instructions=(
                "Summarize the user's durable fitness-coach context in under 180 words. "
                "Keep stable preferences, goals, constraints, recurring patterns, and recent "
                "coach commitments. Do not include sensitive speculation."
            ),
        )
        result = await agent.run(
            "Previous summary:\n"
            f"{previous_summary or '(none)'}\n\n"
            "Current backend state and successful coach history:\n"
            f"{state.model_dump_json(by_alias=True)}\n\n"
            f"{[message.model_dump(mode='json') for message in history[-40:]]}"
        )
        return result.output.summary.strip()

    async def _stream_model_outputs(
        self, model_name: str, request: CoachRequest, memory_summary: str
    ) -> AsyncIterator[CoachOutput]:
        model = GoogleModel(
            model_name,
            provider=GoogleProvider(api_key=self.settings.gemini_api_key),
        )
        agent = Agent(
            model,
            output_type=NativeOutput(CoachOutput),
            instructions=SYSTEM_PROMPT,
        )
        async with agent.run_stream(
            self._build_prompt(request, memory_summary)
        ) as result:
            async for output in result.stream_output(debounce_by=0.08):
                yield output

    def _candidate_models(self) -> list[str]:
        names = [self.settings.gemini_model, *self.settings.fallback_models]
        return list(dict.fromkeys(name.strip() for name in names if name.strip()))

    def _build_prompt(self, request: CoachRequest, memory_summary: str = "") -> str:
        return (
            "Use this backend-owned user data. The database is the source of truth.\n\n"
            "Long-term conversation summary:\n"
            f"{memory_summary or '(none yet)'}\n\n"
            "Current profile, activities, recent successful coach messages, and new user message:\n"
            f"{request.model_dump_json(by_alias=True)}"
        )
