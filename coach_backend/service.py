import asyncio
from collections.abc import AsyncGenerator

from pydantic_ai import Agent
from pydantic_ai.models.google import GoogleModel
from pydantic_ai.providers.google import GoogleProvider

from coach_backend.models import CoachOutput, CoachRequest, SafetyStatus
from coach_backend.safety import DISCLAIMER, post_check, safety_fallback
from coach_backend.settings import Settings


async def safety_check_async(text: str) -> SafetyStatus:
    """Run the sync regex-based safety check on a worker thread.

    Keeps the FastAPI event loop unblocked when the check is invoked
    from streaming hot paths or concurrent endpoints.
    """
    return await asyncio.to_thread(post_check, text)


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
        self, request: CoachRequest
    ) -> AsyncGenerator[CoachOutput, None]:
        input_safety = await safety_check_async(request.user_message)
        if not input_safety.safe:
            yield safety_fallback(input_safety.reason or "unsafe-request")
            return

        if not self.settings.gemini_api_key:
            raise MissingGeminiApiKey("GEMINI_API_KEY is not configured in local .env.")

        model = GoogleModel(
            self.settings.gemini_model,
            provider=GoogleProvider(api_key=self.settings.gemini_api_key),
        )
        agent = Agent(model, output_type=CoachOutput, instructions=SYSTEM_PROMPT)

        async with agent.run_stream(self._build_prompt(request)) as result:
            async for output in result.stream_output(debounce_by=None):
                output_safety = await safety_check_async(output.reply)
                if not output_safety.safe:
                    yield safety_fallback(output_safety.reason or "unsafe-response")
                    return
                yield output

    def _build_prompt(self, request: CoachRequest) -> str:
        return (
            "Use this current client-side app state. Do not assume any server memory exists.\n\n"
            f"{request.model_dump_json(by_alias=True)}"
        )
