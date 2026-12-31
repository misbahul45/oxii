from __future__ import annotations

from oxii.core.config import LLMProvider, Settings
from oxii.infrastructure.llm.base import ProviderError, ReasoningProvider
from oxii.infrastructure.llm.mock import MockReasoningProvider
from oxii.infrastructure.llm.openai import OpenAIReasoningProvider


def create_reasoning_provider(settings: Settings) -> ReasoningProvider:
    if settings.llm_provider is LLMProvider.MOCK:
        return MockReasoningProvider(model=settings.llm_model)
    api_key = settings.openai_api_key.get_secret_value()
    if not api_key:
        raise ProviderError(
            "LLM_CONFIGURATION_ERROR",
            "OPENAI_API_KEY is required when LLM_PROVIDER=openai",
        )
    return OpenAIReasoningProvider(
        model=settings.llm_model,
        api_key=api_key,
        base_url=settings.openai_api_base_url,
        timeout_seconds=settings.llm_request_timeout,
    )
