from unittest.mock import patch

import pytest
from pydantic import ValidationError

from oxii.core.config import Settings
from oxii.infrastructure.llm.factory import create_reasoning_provider


def test_configured_endpoint_is_forwarded_to_langchain() -> None:
    settings = Settings.model_validate(
        {
            "llm_provider": "openai",
            "llm_model": "gpt-4.1-mini",
            "openai_api_base_url": "https://ai.flaz.id/v1/",
            "openai_api_key": "only-for-unit-test",
        }
    )
    with patch("oxii.infrastructure.llm.openai.ChatOpenAI") as client:
        provider = create_reasoning_provider(settings)
        assert client.call_args.kwargs["base_url"] == "https://ai.flaz.id/v1"
        assert provider.model == "gpt-4.1-mini"
        assert not provider.is_mock


@pytest.mark.parametrize(
    "url", ["http://ai.flaz.id/v1", "https://a:b@test/v1", "https://test/v1?q=1"]
)
def test_rejects_unsafe_endpoint(url: str) -> None:
    with pytest.raises(ValidationError):
        Settings.model_validate({"openai_api_base_url": url})
