from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from oxii.core.config import Settings
from oxii.infrastructure.llm.base import ProviderError
from oxii.infrastructure.llm.embeddings import OpenAIEmbeddingProvider
from oxii.infrastructure.llm.factory import (
    EMBEDDING_DIMENSIONS,
    EMBEDDING_MODEL,
    create_embedding_provider,
)
from oxii.modules.knowledge.search import MAX_VECTOR_DIMENSIONS

BASE_URL = "https://ai.flaz.id/v1"
MODEL = "text-embedding-3-small"


def provider_response(
    vectors: list[list[float]], indices: list[int] | None = None
) -> SimpleNamespace:
    if indices is None:
        indices = list(range(len(vectors)))
    return SimpleNamespace(
        data=[
            SimpleNamespace(index=index, embedding=vector)
            for index, vector in zip(indices, vectors, strict=True)
        ]
    )


def make_provider(dimensions: int = 512) -> OpenAIEmbeddingProvider:
    return OpenAIEmbeddingProvider(
        api_key="unit-test-key",
        model=MODEL,
        base_url=BASE_URL,
        dimensions=dimensions,
        timeout_seconds=5.0,
    )


def test_constructor_rejects_dimensions_outside_the_vector_budget():
    for dimensions in (0, -1, MAX_VECTOR_DIMENSIONS + 1):
        with pytest.raises(ProviderError):
            make_provider(dimensions=dimensions)


def test_constructor_requires_an_api_key():
    with pytest.raises(ProviderError):
        OpenAIEmbeddingProvider(
            api_key="",
            model=MODEL,
            base_url=BASE_URL,
            dimensions=512,
            timeout_seconds=5.0,
        )


async def test_embed_returns_vectors_matching_the_requested_dimensions():
    with patch("openai.AsyncOpenAI") as client_cls:
        create = AsyncMock(return_value=provider_response([[0.25] * 512, [0.5] * 512]))
        client_cls.return_value.embeddings.create = create
        provider = make_provider()
        vectors = await provider.embed(["nota retur", "bukti pembelian"])
    assert vectors == [[0.25] * 512, [0.5] * 512]
    create.assert_awaited_once_with(
        model=MODEL, input=["nota retur", "bukti pembelian"], dimensions=512
    )


async def test_embed_skips_the_provider_for_empty_input():
    with patch("openai.AsyncOpenAI") as client_cls:
        create = AsyncMock()
        client_cls.return_value.embeddings.create = create
        provider = make_provider()
        assert await provider.embed([]) == []
    create.assert_not_awaited()


async def test_embed_rejects_a_wrong_number_of_vectors():
    with patch("openai.AsyncOpenAI") as client_cls:
        client_cls.return_value.embeddings.create = AsyncMock(
            return_value=provider_response([[0.25] * 512])
        )
        provider = make_provider()
        with pytest.raises(ProviderError):
            await provider.embed(["satu", "dua"])


async def test_embed_rejects_unexpected_input_indices():
    with patch("openai.AsyncOpenAI") as client_cls:
        client_cls.return_value.embeddings.create = AsyncMock(
            return_value=provider_response([[0.25] * 512, [0.5] * 512], indices=[0, 0])
        )
        provider = make_provider()
        with pytest.raises(ProviderError):
            await provider.embed(["satu", "dua"])


async def test_embed_rejects_an_unexpected_vector_length():
    with patch("openai.AsyncOpenAI") as client_cls:
        client_cls.return_value.embeddings.create = AsyncMock(
            return_value=provider_response([[0.25] * 511])
        )
        provider = make_provider(dimensions=512)
        with pytest.raises(ProviderError):
            await provider.embed(["satu"])


async def test_embed_rejects_non_finite_values():
    for invalid in (float("nan"), float("inf"), float("-inf")):
        with patch("openai.AsyncOpenAI") as client_cls:
            client_cls.return_value.embeddings.create = AsyncMock(
                return_value=provider_response([[invalid] * 512])
            )
            provider = make_provider()
            with pytest.raises(ProviderError):
                await provider.embed(["satu"])


async def test_embed_wraps_provider_failures():
    with patch("openai.AsyncOpenAI") as client_cls:
        client_cls.return_value.embeddings.create = AsyncMock(
            side_effect=RuntimeError("gateway unavailable")
        )
        provider = make_provider()
        with pytest.raises(ProviderError) as error:
            await provider.embed(["satu"])
    assert error.value.code == "LLM_PROVIDER_ERROR"


def test_create_embedding_provider_returns_none_for_the_mock_provider():
    settings = Settings.model_validate({"llm_provider": "mock"})
    assert create_embedding_provider(settings) is None


async def test_create_embedding_provider_builds_the_live_client():
    settings = Settings.model_validate(
        {
            "llm_provider": "openai",
            "openai_api_base_url": BASE_URL,
            "openai_api_key": "factory-unit-test-key",
            "llm_request_timeout": 7.5,
        }
    )
    with patch("openai.AsyncOpenAI") as client_cls:
        provider = create_embedding_provider(settings)
        assert provider is not None
        client_cls.assert_not_called()
        client_cls.return_value.embeddings.create = AsyncMock(
            return_value=provider_response([[0.1] * EMBEDDING_DIMENSIONS])
        )
        await provider.embed(["nota"])
        client_cls.assert_called_once_with(
            api_key="factory-unit-test-key", base_url=BASE_URL, timeout=7.5, max_retries=2
        )
    assert provider is not None
    assert provider.model == EMBEDDING_MODEL == "text-embedding-3-small"
    assert provider.dimensions == EMBEDDING_DIMENSIONS == MAX_VECTOR_DIMENSIONS


def test_create_embedding_provider_requires_an_api_key():
    settings = Settings.model_validate({"llm_provider": "openai", "openai_api_key": ""})
    with pytest.raises(ProviderError):
        create_embedding_provider(settings)
