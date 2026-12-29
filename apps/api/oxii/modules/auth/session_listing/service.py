from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.security import Identity
from oxii.modules.auth.session_listing import repository as listing_repo
from oxii.modules.auth.session_listing.schemas import SessionSummary


class SessionListingService:
    def __init__(self, *, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def list_sessions(self, *, identity: Identity) -> list[SessionSummary]:
        now = datetime.now(UTC)
        async with self._session_factory() as session:
            records = await listing_repo.list_active_sessions(
                session,
                tenant_id=identity.tenant_id,
                user_id=identity.user_id,
                now=now,
            )
        return [
            SessionSummary(
                id=record.id,
                created_at=record.created_at,
                expires_at=record.expires_at,
                current=identity.session_id is not None and record.id == identity.session_id,
            )
            for record in records
        ]
