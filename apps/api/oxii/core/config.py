"""Validated application configuration.

Secrets are stored as pydantic ``SecretStr`` so accidental logging or repr of
the settings object does not expose credentials. Validation fails closed in
production and preview: missing or placeholder values raise at startup instead
of silently enabling insecure defaults.
"""

from __future__ import annotations

from enum import StrEnum
from functools import lru_cache
from typing import Any
from urllib.parse import urlsplit

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PLACEHOLDER_VALUES = frozenset(
    {"", "replace_me", "changeme", "change-me", "your-value-here", "secret"}
)


class AppEnv(StrEnum):
    DEVELOPMENT = "development"
    TEST = "test"
    PREVIEW = "preview"
    PRODUCTION = "production"


class RedisProvider(StrEnum):
    LOCAL = "local"
    UPSTASH = "upstash"


class JobDispatchProvider(StrEnum):
    QSTASH = "qstash"
    LOCAL_TEST = "local_test"


class LLMProvider(StrEnum):
    MOCK = "mock"
    OPENAI = "openai"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "OXII"
    app_env: AppEnv = AppEnv.DEVELOPMENT
    vercel_env: str = ""
    app_version: str = "0.1.0"
    log_level: str = "INFO"

    database_url: str = "postgresql+asyncpg://oxii:oxii_local_dev_password@127.0.0.1:5432/oxii"
    database_direct_url: str = "postgresql://oxii:oxii_local_dev_password@127.0.0.1:5432/oxii"

    redis_provider: RedisProvider = RedisProvider.LOCAL
    redis_url: str = "redis://127.0.0.1:6379/0"
    upstash_redis_rest_url: str = ""
    upstash_redis_rest_token: SecretStr = SecretStr("")

    job_dispatch_provider: JobDispatchProvider = JobDispatchProvider.LOCAL_TEST
    qstash_url: str = ""
    qstash_token: SecretStr = SecretStr("")
    qstash_current_signing_key: SecretStr = SecretStr("")
    qstash_next_signing_key: SecretStr = SecretStr("")

    api_base_url: str = "http://127.0.0.1:8000"
    web_base_url: str = "http://127.0.0.1:3000"

    internal_api_secret: SecretStr = SecretStr("")
    session_secret: SecretStr = SecretStr("")
    payments_provider: str = "sandbox"
    payments_webhook_secret: SecretStr = SecretStr("")
    session_ttl_seconds: int = 60 * 60 * 8
    auth_instant_activation: bool = True
    auth_verification_ttl_seconds: int = 60 * 60 * 24
    auth_reset_ttl_seconds: int = 60 * 60
    auth_idempotency_ttl_seconds: int = 60 * 60 * 24
    auth_registration_rate_limit_per_hour: int = 10
    auth_reset_rate_limit_per_hour: int = 5
    auth_delivery_max_attempts: int = 5
    auth_delivery_claim_seconds: int = 120
    auth_deactivation_retention_days: int = 30
    demo_email: str = "demo@oxii.local"
    demo_password_hash: SecretStr = SecretStr("")

    resend_api_key: SecretStr = SecretStr("")
    resend_from_email: str = ""
    resend_dev_recipient: str = "delivered@resend.dev"

    llm_provider: LLMProvider = LLMProvider.MOCK
    llm_model: str = "mock-oxii-reasoner-v1"
    openai_api_base_url: str = "https://api.openai.com/v1"
    openai_api_key: SecretStr = SecretStr("")
    llm_request_timeout: float = 20.0
    development_ai_workspace: str = ""
    development_ai_plan_code: str = "TRIAL"

    langfuse_public_key: SecretStr = SecretStr("")
    langfuse_secret_key: SecretStr = SecretStr("")
    langfuse_host: str = "https://cloud.langfuse.com"

    job_timeout_seconds: int = 45
    job_lease_seconds: int = 60
    job_max_attempts: int = 3
    job_cache_ttl_seconds: int = 300
    job_rate_limit_per_minute: int = 30
    job_max_task_chars: int = 4000
    max_request_body_bytes: int = 65536

    cors_origins: list[str] = []

    @field_validator("openai_api_base_url")
    @classmethod
    def _validate_openai_base(cls, value: str) -> str:
        url = urlsplit(value)
        if (
            url.scheme != "https"
            or not url.hostname
            or url.username is not None
            or url.query
            or url.fragment
            or "\\" in value
            or any(char.isspace() for char in value)
        ):
            raise ValueError("OPENAI_API_BASE_URL must be an HTTPS endpoint without credentials")
        return value.rstrip("/")

    @field_validator("log_level")
    @classmethod
    def _validate_log_level(cls, value: str) -> str:
        level = value.upper()
        if level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raise ValueError("LOG_LEVEL must be a standard Python log level")
        return level

    @field_validator("database_url")
    @classmethod
    def _validate_async_database_url(cls, value: str) -> str:
        if not value.startswith("postgresql+asyncpg://"):
            raise ValueError("DATABASE_URL must use the asyncpg driver (postgresql+asyncpg://...)")
        return value

    @field_validator("database_direct_url")
    @classmethod
    def _validate_direct_database_url(cls, value: str) -> str:
        if not value.startswith("postgresql://"):
            raise ValueError(
                "DATABASE_DIRECT_URL must be a plain psycopg URL (postgresql://...) "
                "for migrations and checkpoint storage"
            )
        return value

    @field_validator("demo_email")
    @classmethod
    def _validate_demo_email(cls, value: str) -> str:
        email = value.strip().lower()
        if "@" not in email or len(email) > 320:
            raise ValueError("DEMO_EMAIL must be a valid email address")
        return email

    @field_validator("resend_dev_recipient")
    @classmethod
    def _validate_resend_dev_recipient(cls, value: str) -> str:
        email = value.strip().lower()
        if "@" not in email or not email.endswith("@resend.dev") or len(email) > 320:
            raise ValueError("RESEND_DEV_RECIPIENT must be a single @resend.dev mailbox")
        return email

    @field_validator("session_ttl_seconds")
    @classmethod
    def _validate_session_ttl(cls, value: int) -> int:
        if not 60 <= value <= 60 * 60 * 24 * 7:
            raise ValueError("SESSION_TTL_SECONDS must be between 60 and 604800")
        return value

    @field_validator("auth_verification_ttl_seconds", "auth_reset_ttl_seconds")
    @classmethod
    def _validate_auth_token_ttl(cls, value: int) -> int:
        if not 60 <= value <= 60 * 60 * 24 * 7:
            raise ValueError("Authentication token lifetimes must be between 60 and 604800 seconds")
        return value

    @field_validator("auth_idempotency_ttl_seconds")
    @classmethod
    def _validate_auth_idempotency_ttl(cls, value: int) -> int:
        if not 60 <= value <= 60 * 60 * 24 * 30:
            raise ValueError("AUTH_IDEMPOTENCY_TTL_SECONDS must be between 60 and 2592000")
        return value

    @field_validator("auth_registration_rate_limit_per_hour", "auth_reset_rate_limit_per_hour")
    @classmethod
    def _validate_auth_rate_limit(cls, value: int) -> int:
        if not 1 <= value <= 1000:
            raise ValueError("Authentication rate limits must be between 1 and 1000 per hour")
        return value

    @field_validator("auth_delivery_max_attempts")
    @classmethod
    def _validate_auth_delivery_attempts(cls, value: int) -> int:
        if not 1 <= value <= 10:
            raise ValueError("AUTH_DELIVERY_MAX_ATTEMPTS must be between 1 and 10")
        return value

    @field_validator("auth_delivery_claim_seconds")
    @classmethod
    def _validate_auth_claim_window(cls, value: int) -> int:
        if not 30 <= value <= 3600:
            raise ValueError("AUTH_DELIVERY_CLAIM_SECONDS must be between 30 and 3600")
        return value

    @field_validator("auth_deactivation_retention_days")
    @classmethod
    def _validate_auth_retention(cls, value: int) -> int:
        if not 1 <= value <= 3650:
            raise ValueError("AUTH_DEACTIVATION_RETENTION_DAYS must be between 1 and 3650")
        return value

    @model_validator(mode="after")
    def _validate_operational_invariants(self) -> Settings:
        if self.vercel_env in {"preview", "production"} and self.app_env.value != self.vercel_env:
            raise ValueError("APP_ENV must match VERCEL_ENV on deployed services")
        if self.is_production_like and (
            self.llm_provider is not LLMProvider.OPENAI
            or not self.llm_model.strip()
            or self.llm_model.strip().lower().startswith("mock")
        ):
            raise ValueError("Preview and production require a live LLM provider and model")
        if self.job_lease_seconds <= self.job_timeout_seconds:
            raise ValueError(
                "JOB_LEASE_SECONDS must be greater than JOB_TIMEOUT_SECONDS so a lease "
                "does not expire while the job is still executing"
            )
        if self.job_max_attempts < 1 or self.job_max_attempts > 10:
            raise ValueError("JOB_MAX_ATTEMPTS must be between 1 and 10")
        if self.job_cache_ttl_seconds < 1:
            raise ValueError("JOB_CACHE_TTL_SECONDS must be positive")
        if self.job_rate_limit_per_minute < 1:
            raise ValueError("JOB_RATE_LIMIT_PER_MINUTE must be positive")
        if self.job_max_task_chars < 1 or self.job_max_task_chars > 20000:
            raise ValueError("JOB_MAX_TASK_CHARS must be between 1 and 20000")
        if self.llm_request_timeout <= 0:
            raise ValueError("LLM_REQUEST_TIMEOUT must be positive")
        if self.app_env in {AppEnv.PRODUCTION, AppEnv.PREVIEW}:
            self._validate_production()
        elif self.job_dispatch_provider is JobDispatchProvider.LOCAL_TEST and (
            self.app_env is AppEnv.DEVELOPMENT
        ):
            # Explicit development-only transport. Never allowed in production or preview.
            pass
        return self

    def _validate_production(self) -> None:
        def require_secret(name: str, value: SecretStr, min_length: int = 32) -> None:
            raw = value.get_secret_value()
            if raw.strip().lower() in PLACEHOLDER_VALUES or len(raw) < min_length:
                raise ValueError(
                    f"{name} must be set to a non-placeholder value of at least "
                    f"{min_length} characters in {self.app_env.value}"
                )

        require_secret("INTERNAL_API_SECRET", self.internal_api_secret)
        require_secret("SESSION_SECRET", self.session_secret)
        require_secret("DEMO_PASSWORD_HASH", self.demo_password_hash, min_length=20)

        if self.redis_provider is not RedisProvider.UPSTASH:
            raise ValueError("REDIS_PROVIDER must be 'upstash' in production")
        if not self.upstash_redis_rest_url.startswith("https://"):
            raise ValueError("UPSTASH_REDIS_REST_URL must be an https URL in production")
        require_secret("UPSTASH_REDIS_REST_TOKEN", self.upstash_redis_rest_token, 10)

        if self.job_dispatch_provider is not JobDispatchProvider.QSTASH:
            raise ValueError(
                "JOB_DISPATCH_PROVIDER must be 'qstash' in production; "
                "the local_test transport is development-only"
            )
        require_secret("QSTASH_TOKEN", self.qstash_token, 10)
        require_secret("QSTASH_CURRENT_SIGNING_KEY", self.qstash_current_signing_key, 10)
        require_secret("QSTASH_NEXT_SIGNING_KEY", self.qstash_next_signing_key, 10)
        if self.qstash_url and not self.qstash_url.startswith("https://"):
            raise ValueError("QSTASH_URL must be https or empty in production")

        if not self.api_base_url.startswith("https://"):
            raise ValueError("API_BASE_URL must be https in production")
        if not self.web_base_url.startswith("https://"):
            raise ValueError("WEB_BASE_URL must be https in production")

        if self.llm_provider is LLMProvider.OPENAI:
            require_secret("OPENAI_API_KEY", self.openai_api_key, 10)

        for name, url in (
            ("UPSTASH_REDIS_REST_URL", self.upstash_redis_rest_url),
            ("API_BASE_URL", self.api_base_url),
            ("WEB_BASE_URL", self.web_base_url),
            ("LANGFUSE_HOST", self.langfuse_host),
        ):
            if url and "://" not in url:
                raise ValueError(f"{name} must be a valid URL")

        leaked = [origin for origin in self.cors_origins if origin.strip() == "*"]
        if leaked:
            raise ValueError("Wildcard CORS origins are not allowed")

    @property
    def is_production_like(self) -> bool:
        return self.app_env in {AppEnv.PRODUCTION, AppEnv.PREVIEW}

    @property
    def internal_api_secret_value(self) -> str:
        return self.internal_api_secret.get_secret_value()

    @property
    def session_secret_value(self) -> str:
        return self.session_secret.get_secret_value()

    @property
    def payments_webhook_secret_value(self) -> str:
        return self.payments_webhook_secret.get_secret_value()

    @property
    def demo_password_hash_value(self) -> str:
        return self.demo_password_hash.get_secret_value()

    @property
    def qstash_callback_url(self) -> str:
        return f"{self.api_base_url.rstrip('/')}/internal/jobs/execute"

    @property
    def langfuse_enabled(self) -> bool:
        return bool(
            self.langfuse_public_key.get_secret_value()
            and self.langfuse_secret_key.get_secret_value()
        )

    def public_config(self) -> dict[str, Any]:
        """Non-sensitive configuration safe to render in the UI."""
        return {
            "environment": self.app_env.value,
            "app_version": self.app_version,
            "llm_provider": self.llm_provider.value,
            "llm_model": self.llm_model,
            "job_dispatch_provider": self.job_dispatch_provider.value,
            "job_timeout_seconds": self.job_timeout_seconds,
            "job_max_attempts": self.job_max_attempts,
        }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


def reset_settings_cache() -> None:
    get_settings.cache_clear()
