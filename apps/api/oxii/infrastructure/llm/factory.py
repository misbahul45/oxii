from __future__ import annotations

from oxii.core.config import LLMProvider, Settings
from oxii.infrastructure.llm.base import ProviderError, ReasoningProvider
from oxii.infrastructure.llm.embeddings import OpenAIEmbeddingProvider
from oxii.infrastructure.llm.mock import MockReasoningProvider
from oxii.infrastructure.llm.openai import OpenAIReasoningProvider
from oxii.modules.knowledge.search import MAX_VECTOR_DIMENSIONS

EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_DIMENSIONS = MAX_VECTOR_DIMENSIONS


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


def create_embedding_provider(settings: Settings) -> OpenAIEmbeddingProvider | None:
    if settings.llm_provider is LLMProvider.MOCK:
        return None
    api_key = settings.openai_api_key.get_secret_value()
    if not api_key:
        raise ProviderError(
            "LLM_CONFIGURATION_ERROR",
            "OPENAI_API_KEY is required when LLM_PROVIDER=openai",
        )
    return OpenAIEmbeddingProvider(
        api_key=api_key,
        model=EMBEDDING_MODEL,
        base_url=settings.openai_api_base_url,
        dimensions=EMBEDDING_DIMENSIONS,
        timeout_seconds=settings.llm_request_timeout,
    )
