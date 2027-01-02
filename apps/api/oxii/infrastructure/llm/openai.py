"""OpenAI-compatible reasoning provider with structured output and timeouts."""

from __future__ import annotations

import asyncio
from functools import cached_property
from typing import TYPE_CHECKING

from langchain_core.messages import HumanMessage, SystemMessage

from oxii.infrastructure.llm.base import (
    LLMStructuredOutput,
    ProviderError,
    ReasoningOutput,
    ReasoningProvider,
    ReasoningRequest,
)

if TYPE_CHECKING:
    from langchain_core.language_models import LanguageModelInput
    from langchain_core.runnables import Runnable

_SYSTEM_PROMPT = (
    "You are the OXII business reasoning agent. Return concise, structured, "
    "decision-oriented analysis grounded only in the provided task and context. "
    "Do not invent statistics or claim external actions were executed."
)


class OpenAIReasoningProvider(ReasoningProvider):
    def __init__(
        self,
        *,
        model: str,
        api_key: str,
        timeout_seconds: float,
        base_url: str = "https://api.openai.com/v1",
        max_retries: int = 2,
    ) -> None:
        if not api_key:
            raise ProviderError("LLM_CONFIGURATION_ERROR", "OPENAI_API_KEY is required")
        self._model = model
        self._timeout_seconds = timeout_seconds
        self._api_key = api_key
        self._base_url = base_url
        self._max_retries = max_retries

    @cached_property
    def _structured(self) -> Runnable[LanguageModelInput, object]:
        from langchain_openai import ChatOpenAI

        chat = ChatOpenAI(
            model=self._model,
            api_key=self._api_key,
            base_url=self._base_url,
            timeout=self._timeout_seconds,
            max_retries=self._max_retries,
            temperature=0,
        )
        return chat.with_structured_output(LLMStructuredOutput)

    @property
    def name(self) -> str:
        return "openai"

    @property
    def model(self) -> str:
        return self._model

    @property
    def is_mock(self) -> bool:
        return False

    async def generate_structured(self, request: ReasoningRequest) -> ReasoningOutput:
        content = (
            f"Task: {request.task}\n"
            f"Intent: {request.intent}\n"
            f"Agent: {request.selected_agent}\n"
            f"Iteration: {request.iteration}\n"
            f"Business context: {request.business_context}"
        )
        messages = [SystemMessage(content=_SYSTEM_PROMPT), HumanMessage(content=content)]
        try:
            result = await asyncio.wait_for(
                self._structured.ainvoke(messages),
                timeout=self._timeout_seconds + 1.0,
            )
        except TimeoutError as exc:
            raise ProviderError("LLM_TIMEOUT", "The language model request timed out") from exc
        except Exception as exc:
            raise ProviderError("LLM_PROVIDER_ERROR", "The language model request failed") from exc
        if not isinstance(result, LLMStructuredOutput):
            try:
                result = LLMStructuredOutput.model_validate(result)
            except Exception as exc:
                raise ProviderError(
                    "LLM_INVALID_OUTPUT", "The language model returned invalid structured output"
                ) from exc
        return ReasoningOutput(
            summary=result.summary,
            key_points=result.key_points,
            recommended_actions=result.recommended_actions,
            confidence=result.confidence,
            provider=self.name,
            model=self._model,
            is_mock=False,
            disclaimer=None,
        )
