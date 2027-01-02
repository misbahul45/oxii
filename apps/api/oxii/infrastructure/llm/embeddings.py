from __future__ import annotations

import asyncio
from collections.abc import Sequence
from functools import cached_property
from math import isfinite
from typing import TYPE_CHECKING

from oxii.infrastructure.llm.base import ProviderError
from oxii.modules.knowledge.search import MAX_VECTOR_DIMENSIONS, EmbeddingProvider

if TYPE_CHECKING:
    from openai import AsyncOpenAI


class OpenAIEmbeddingProvider(EmbeddingProvider):
    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        base_url: str,
        dimensions: int,
        timeout_seconds: float,
        max_retries: int = 2,
    ) -> None:
        if not api_key:
            raise ProviderError("LLM_CONFIGURATION_ERROR", "OPENAI_API_KEY is required")
        if not 1 <= dimensions <= MAX_VECTOR_DIMENSIONS:
            raise ProviderError(
                "LLM_CONFIGURATION_ERROR",
                f"Embedding dimensions must be between 1 and {MAX_VECTOR_DIMENSIONS}",
            )
        self._model = model
        self._dimensions = dimensions
        self._timeout_seconds = timeout_seconds
        self._api_key = api_key
        self._base_url = base_url
        self._max_retries = max_retries

    @cached_property
    def _client(self) -> AsyncOpenAI:
        from openai import AsyncOpenAI

        return AsyncOpenAI(
            api_key=self._api_key,
            base_url=self._base_url,
            timeout=self._timeout_seconds,
            max_retries=self._max_retries,
        )

    @property
    def model(self) -> str:
        return self._model

    @property
    def dimensions(self) -> int:
        return self._dimensions

    async def embed(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        try:
            response = await asyncio.wait_for(
                self._client.embeddings.create(
                    model=self._model,
                    input=list(texts),
                    dimensions=self._dimensions,
                ),
                timeout=self._timeout_seconds + 1.0,
            )
        except TimeoutError as exc:
            raise ProviderError("LLM_TIMEOUT", "The embedding request timed out") from exc
        except Exception as exc:
            raise ProviderError("LLM_PROVIDER_ERROR", "The embedding request failed") from exc
        data = response.data
        if len(data) != len(texts):
            raise ProviderError(
                "LLM_INVALID_OUTPUT",
                "The embedding provider returned an unexpected number of vectors",
            )
        if [item.index for item in data] != list(range(len(texts))):
            raise ProviderError(
                "LLM_INVALID_OUTPUT", "The embedding provider returned unexpected input indices"
            )
        vectors: list[list[float]] = []
        for item in data:
            embedding = item.embedding
            if len(embedding) != self._dimensions:
                raise ProviderError(
                    "LLM_INVALID_OUTPUT",
                    "The embedding provider returned an unexpected vector length",
                )
            if not all(isfinite(value) for value in embedding):
                raise ProviderError(
                    "LLM_INVALID_OUTPUT", "The embedding provider returned a non-finite value"
                )
            vectors.append([float(value) for value in embedding])
        return vectors
