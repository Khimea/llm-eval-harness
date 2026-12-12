"""Model adapters. Real providers are imported lazily so the core has no dependencies."""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass
class ModelResponse:
    text: str
    input_tokens: int = 0
    output_tokens: int = 0


class Model(Protocol):
    name: str

    async def generate(self, prompt: str) -> ModelResponse: ...


class FakeModel:
    """Deterministic model for tests and demos.

    answers: prompt -> answer. Unknown prompts get `default`.
    fail_first: raise this many times before succeeding (to test retries).
    delay: seconds to sleep per call (to test timeouts and concurrency).
    """

    def __init__(self, answers: dict[str, str] | None = None, default: str = "I don't know",
                 fail_first: int = 0, delay: float = 0.0, name: str = "fake"):
        self.name = name
        self.answers = answers or {}
        self.default = default
        self._failures_left = fail_first
        self.delay = delay
        self.calls = 0
        self.active = 0
        self.max_active = 0

    async def generate(self, prompt: str) -> ModelResponse:
        self.calls += 1
        self.active += 1
        self.max_active = max(self.max_active, self.active)
        try:
            if self.delay:
                await asyncio.sleep(self.delay)
            if self._failures_left > 0:
                self._failures_left -= 1
                raise ConnectionError("simulated transient failure")
            text = self.answers.get(prompt, self.default)
            return ModelResponse(text, input_tokens=len(prompt.split()), output_tokens=len(text.split()))
        finally:
            self.active -= 1


class AnthropicModel:
    """Thin adapter over the official SDK. Needs `pip install .[anthropic]` and ANTHROPIC_API_KEY."""

    def __init__(self, model: str, max_tokens: int = 1024):
        from anthropic import AsyncAnthropic  # lazy import

        self.name = f"anthropic:{model}"
        self._model = model
        self._max_tokens = max_tokens
        self._client = AsyncAnthropic()

    async def generate(self, prompt: str) -> ModelResponse:
        msg = await self._client.messages.create(
            model=self._model, max_tokens=self._max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
        text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
        return ModelResponse(text, msg.usage.input_tokens, msg.usage.output_tokens)


class OpenAIModel:
    """Thin adapter over the official SDK. Needs `pip install .[openai]` and OPENAI_API_KEY."""

    def __init__(self, model: str, max_tokens: int = 1024, client=None):
        self.name = f"openai:{model}"
        self._model = model
        self._max_tokens = max_tokens
        if client is None:
            from openai import AsyncOpenAI  # lazy import

            client = AsyncOpenAI()
        self._client = client

    async def generate(self, prompt: str) -> ModelResponse:
        # `max_completion_tokens` replaces `max_tokens`, which newer models reject with a 400.
        r = await self._client.chat.completions.create(
            model=self._model, max_completion_tokens=self._max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
        u = r.usage
        return ModelResponse(r.choices[0].message.content or "", u.prompt_tokens, u.completion_tokens)


def load_model(spec: str) -> Model:
    """'fake' | 'fake:answers.json' | 'anthropic:<model>' | 'openai:<model>'."""
    kind, _, arg = spec.partition(":")
    if kind == "fake":
        answers = json.loads(Path(arg).read_text(encoding="utf-8")) if arg else {}
        return FakeModel(answers, name=spec)
    if kind == "anthropic" and arg:
        return AnthropicModel(arg)
    if kind == "openai" and arg:
        return OpenAIModel(arg)
    raise ValueError(f"Unknown model spec {spec!r}. Use fake[:answers.json], anthropic:<model> or openai:<model>.")
