"""Bounded in-process background runner for the development test transport.

Production dispatch is handled by QStash. This runner only exists so local
development and tests can execute the same job pipeline without an external
service. Tasks are tracked so shutdown can cancel them cleanly and tests can
await completion deterministically.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from typing import Any

from oxii.core.logging import get_logger


class BackgroundTaskRunner:
    def __init__(self) -> None:
        self._tasks: set[asyncio.Task[Any]] = set()
        self._logger = get_logger("oxii.background")

    def submit(self, factory: Callable[[], Awaitable[Any]], *, name: str = "task") -> None:
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            self._logger.warning("background_task_no_loop", task_name=name)
            return

        async def run() -> Any:
            return await factory()

        task = loop.create_task(run(), name=name)
        self._tasks.add(task)
        task.add_done_callback(self._on_done)

    def _on_done(self, task: asyncio.Task[Any]) -> None:
        self._tasks.discard(task)
        if task.cancelled():
            return
        exc = task.exception()
        if exc is not None:
            self._logger.error(
                "background_task_failed",
                task_name=task.get_name(),
                error_type=type(exc).__name__,
            )

    async def wait_all(self, timeout_seconds: float = 30.0) -> None:
        pending = list(self._tasks)
        if pending:
            await asyncio.wait(pending, timeout=timeout_seconds)

    async def shutdown(self, timeout_seconds: float = 5.0) -> None:
        pending = list(self._tasks)
        if not pending:
            return
        for task in pending:
            task.cancel()
        await asyncio.wait(pending, timeout=timeout_seconds)
