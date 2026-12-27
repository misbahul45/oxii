from __future__ import annotations

from typing import Protocol


class JobDispatcher(Protocol):
    @property
    def name(self) -> str: ...

    async def publish(self, *, job_id: str, dispatch_id: str) -> None: ...
