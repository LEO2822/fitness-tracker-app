import asyncio
from collections.abc import AsyncGenerator
from typing import cast

from pydantic_ai import Agent
from pydantic_ai.models.google import GoogleModel
from pydantic_ai.providers.google import GoogleProvider

from coach_backend.models import CoachOutput, CoachRequest, SafetyStatus, TextDelta
from coach_backend.safety import DISCLAIMER, post_check, safety_fallback
from coach_backend.settings import Settings


async def safety_check_async(text: str) -> SafetyStatus:
    return await asyncio.to_thread(post_check, text)


class MissingGeminiApiKey(RuntimeError):
    pass


REPLY_PROMPT = f"""You are a careful fitness coaching assistant.

Reply directly to the user with markdown. Be concise enough to fit a narrow
side panel. Use short paragraphs and bullet lists when helpful.

Rules:
- Give practical fitness coaching about pacing, weekly structure, intensity,
  consistency, and recovery.
- Do not diagnose, prescribe medication, provide medical treatment, or
  encourage training through pain.
- Do not recommend calorie targets under 1200/day.
- Include this disclaimer when relevant: {DISCLAIMER}
"""

STRUCTURE_PROMPT = """You are a planner. Given the user's question and the
coach's already-written markdown reply, produce a compact structured plan
summary. Do not contradict or rewrite the reply — only summarise it.

Return:
- focus: one line capturing the next-session/week focus.
- next_steps: 1 to 4 short concrete actions.
- cautions: 0 to 3 short cautions if any.
- chips: 1 to 4 short follow-up question suggestions for the user.
- safety: leave defaults; backend re-checks safety separately.
- reply: copy the coach's reply verbatim.
"""


TITLE_PROMPT = """Produce a short, descriptive title (3 to 6 words, no quotes,
no trailing punctuation) summarising the topic of the user's question and the
coach's reply. Output only the title text."""


CoachStreamItem = TextDelta | CoachOutput


class CoachService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def stream_outputs(
        self, request: CoachRequest
    ) -> AsyncGenerator[CoachStreamItem, None]:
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

        text_agent = Agent(model, output_type=str, instructions=REPLY_PROMPT)

        prompt = self._build_prompt(request)
        reply_buf: list[str] = []
        async with text_agent.run_stream(prompt) as result:
            async for delta in result.stream_text(delta=True, debounce_by=None):
                if not delta:
                    continue
                reply_buf.append(delta)
                yield TextDelta(delta=delta)

        reply = "".join(reply_buf).strip()
        if not reply:
            yield safety_fallback("empty-response")
            return

        output_safety = await safety_check_async(reply)
        if not output_safety.safe:
            yield safety_fallback(output_safety.reason or "unsafe-response")
            return

        struct_agent = Agent(
            model, output_type=CoachOutput, instructions=STRUCTURE_PROMPT
        )
        struct_prompt = (
            f"User question:\n{request.user_message}\n\n"
            f"Coach reply (markdown):\n{reply}\n"
        )
        struct_result = await struct_agent.run(struct_prompt)
        structured = cast(CoachOutput, struct_result.output)
        structured.reply = reply
        structured.safety = SafetyStatus()
        yield structured

    def _build_prompt(self, request: CoachRequest) -> str:
        return (
            "Use this current client-side app state. Do not assume any server memory exists.\n\n"
            f"{request.model_dump_json(by_alias=True)}"
        )

    async def generate_title(self, user_message: str, reply: str) -> str | None:
        if not self.settings.gemini_api_key:
            return None
        model = GoogleModel(
            self.settings.gemini_model,
            provider=GoogleProvider(api_key=self.settings.gemini_api_key),
        )
        agent = Agent(model, output_type=str, instructions=TITLE_PROMPT)
        prompt = f"User question:\n{user_message}\n\nCoach reply (markdown):\n{reply}\n"
        result = await agent.run(prompt)
        title = result.output.strip().strip('"').strip("'").rstrip(".").strip()
        if not title:
            return None
        return title[:60]
