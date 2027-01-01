import pytest
from pydantic import ValidationError

from oxii.core.config import Settings


@pytest.mark.parametrize("environment", ["preview", "production"])
def test_vercel_cannot_start_development_routes(monkeypatch, environment):
    monkeypatch.setenv("VERCEL_ENV", environment)
    with pytest.raises(ValidationError, match="APP_ENV must match"):
        Settings(app_env="development")


@pytest.mark.parametrize("environment", ["preview", "production"])
@pytest.mark.parametrize(
    ("provider", "model"),
    [("mock", "deepseek-v4-flash"), ("openai", "mock-oxii-reasoner-v1"), ("openai", " ")],
)
def test_deployment_requires_live_ai(monkeypatch, environment, provider, model):
    monkeypatch.setenv("VERCEL_ENV", environment)
    with pytest.raises(ValidationError, match="live LLM"):
        Settings(app_env=environment, llm_provider=provider, llm_model=model)


@pytest.mark.parametrize("environment", ["preview", "production"])
def test_deployment_accepts_explicit_live_configuration(monkeypatch, environment):
    monkeypatch.setenv("VERCEL_ENV", environment)
    fake = "test-only-synthetic-value-" * 2
    settings = Settings(
        app_env=environment,
        llm_provider="openai",
        llm_model="deepseek-v4-flash",
        openai_api_base_url="https://ai.flaz.id/v1",
        openai_api_key=fake,
        internal_api_secret=fake,
        session_secret=fake,
        demo_password_hash=fake,
        redis_provider="upstash",
        upstash_redis_rest_url="https://redis.example.test",
        upstash_redis_rest_token=fake,
        job_dispatch_provider="qstash",
        qstash_url="https://queue.example.test",
        qstash_token=fake,
        qstash_current_signing_key=fake,
        qstash_next_signing_key=fake,
        api_base_url="https://api.example.test",
        web_base_url="https://web.example.test",
    )
    assert settings.is_production_like
    assert settings.llm_model == "deepseek-v4-flash"
