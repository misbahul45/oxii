from __future__ import annotations

import uuid
from typing import Protocol

from sqlalchemy.ext.asyncio import AsyncSession


class TeamPermissionPort(Protocol):
    async def effective_permissions(
        self, session: AsyncSession, *, tenant_id: uuid.UUID, role: str
    ) -> frozenset[str]: ...
