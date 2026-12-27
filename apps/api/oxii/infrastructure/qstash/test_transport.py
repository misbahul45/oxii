"""Development-only transport that executes jobs in-process.

Enabled only when APP_ENV is development/test and JOB_DISPATCH_PROVIDER is
local_test. Production and preview startup reject this provider in Settings.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from oxii.core.background import BackgroundTaskRunner
from oxii.core.config import AppEnv, JobDispatchProvider, Settings
from oxii.core.errors import ConfigError


class TestDispatcher:
    def __init__(
        self, *, settings: Settings, runner: BackgroundTaskRunner
    ) -> None:
        if (
            settings.app_env in {AppEnv.PRODUCTION, AppEnv.PREVIEW}
            or settings.job_dispatch_provider is not JobDispatchProvider.LOCAL_TEST
        ):
            raise ConfigError(
                "The local_test job transport is only available in development or test"
            )
        self._settings = settings
        self._runner = runner
        self._executor: Callable[[str, str], Awaitable[None]] | None = None

    @property
    def name(self) -> str:
        return "local_test"

    def set_executor(self, executor: Callable[[str, str], Awaitable[None]]) -> None:
        self._executor = executor

    async def publish(self, *, job_id: str, dispatch_id: str) -> None:
        executor = self._executor
        if executor is None:
            raise RuntimeError("Test transport executor is not configured")
        self._runner.submit(
            lambda: executor(job_id, dispatch_id),
            name=f"job-execute-{job_id}",
        )
