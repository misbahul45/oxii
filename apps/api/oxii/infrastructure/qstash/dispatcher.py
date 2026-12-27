"""QStash-backed job dispatcher using the official Upstash Python SDK."""

from __future__ import annotations

from qstash import AsyncQStash
from qstash.http import RetryConfig

from oxii.core.config import Settings
from oxii.core.errors import ConfigError


class QStashDispatcher:
    def __init__(self, *, settings: Settings) -> None:
        token = settings.qstash_token.get_secret_value()
        if not token:
            raise ConfigError("QSTASH_TOKEN is required when JOB_DISPATCH_PROVIDER=qstash")
        self._settings = settings
        self._client = AsyncQStash(
            token,
            base_url=settings.qstash_url or None,
            retry=RetryConfig(retries=1, backoff=lambda _: 100),
        )

    @property
    def name(self) -> str:
        return "qstash"

    async def publish(self, *, job_id: str, dispatch_id: str) -> None:
        # Only identifiers travel through QStash; job data is loaded from PostgreSQL
        # after signature verification.
        await self._client.message.publish_json(
            url=self._settings.qstash_callback_url,
            body={"job_id": job_id, "dispatch_id": dispatch_id},
            method="POST",
            retries=max(0, min(self._settings.job_max_attempts - 1, 5)),
            timeout=f"{max(self._settings.job_timeout_seconds, 1)}s",
            deduplication_id=dispatch_id,
        )
