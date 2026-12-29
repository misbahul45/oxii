from __future__ import annotations

import uuid
from typing import Protocol

from sqlalchemy.ext.asyncio import AsyncSession

from oxii.modules.accounts.models import Tenant
from oxii.modules.workspaces.models import WorkspaceMembership


class WorkspaceMembershipPort(Protocol):
    async def get_membership(
        self, session: AsyncSession, *, user_id: uuid.UUID, tenant_id: uuid.UUID
    ) -> WorkspaceMembership | None: ...

    async def list_user_memberships(
        self, session: AsyncSession, *, user_id: uuid.UUID, limit: int, offset: int
    ) -> tuple[list[tuple[WorkspaceMembership, Tenant]], int]: ...

    async def create_membership(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        role: str,
        status: str = "active",
    ) -> WorkspaceMembership: ...

    async def update_role(
        self, session: AsyncSession, *, tenant_id: uuid.UUID, user_id: uuid.UUID, role: str
    ) -> WorkspaceMembership | None: ...
