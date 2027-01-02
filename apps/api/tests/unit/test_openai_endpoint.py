from unittest.mock import AsyncMock, patch

import pytest
from pydantic import ValidationError

from oxii.core.config import Settings
from oxii.infrastructure.llm.base import ProviderError, ReasoningRequest
from oxii.infrastructure.llm.factory import create_reasoning_provider


async def test_configured_endpoint_is_forwarded_to_langchain() -> None:
    settings = Settings.model_validate(
        {
            "llm_provider": "openai",
            "llm_model": "gpt-4.1-mini",
            "openai_api_base_url": "https://ai.flaz.id/v1/",
            "openai_api_key": "only-for-unit-test",
        }
    )
    with patch("langchain_openai.ChatOpenAI") as client:
        provider = create_reasoning_provider(settings)
        client.assert_not_called()
        client.return_value.with_structured_output.return_value.ainvoke = AsyncMock(
            side_effect=TimeoutError
        )
        with pytest.raises(ProviderError, match="timed out"):
            await provider.generate_structured(ReasoningRequest("task", "intent", "agent"))
        assert client.call_args.kwargs["base_url"] == "https://ai.flaz.id/v1"
        assert provider.model == "gpt-4.1-mini"
        assert not provider.is_mock


@pytest.mark.parametrize(
    "url", ["http://ai.flaz.id/v1", "https://a:b@test/v1", "https://test/v1?q=1"]
)
def test_rejects_unsafe_endpoint(url: str) -> None:
    with pytest.raises(ValidationError):
        Settings.model_validate({"openai_api_base_url": url})
