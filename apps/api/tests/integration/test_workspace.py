from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity
from oxii.modules.accounts.models import Tenant, User
from oxii.modules.auth.models import AuthSession
from oxii.modules.workspace.repository import resolve_workspace


@pytest.mark.integration
async def test_workspace_rechecks_membership_and_session_on_every_read() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            tenant = Tenant(name="One", slug=str(uuid4()))
            other = Tenant(name="Two", slug=str(uuid4()))
            db.add_all([tenant, other])
            await db.flush()
            now = datetime.now(UTC)
            user = User(
                tenant_id=tenant.id,
                email=f"{uuid4()}@example.test",
                password_hash="unused",
                role="owner",
                email_verified_at=now,
            )
            db.add(user)
            await db.flush()
            login = AuthSession(
                user_id=user.id, tenant_id=tenant.id, expires_at=now + timedelta(hours=1)
            )
            db.add(login)
            await db.flush()
            actor = Identity(user.id, tenant.id, user.email, "stale", "session", login.id)
            first = await resolve_workspace(db, actor, tenant.slug)
            assert first.tenant_id == tenant.id
            assert first.workspace_slug == tenant.slug
            assert first.membership_role == "owner"
            assert first.membership_status == "active"
            assert await resolve_workspace(db, actor, tenant.slug) == first
            with pytest.raises(ForbiddenError):
                await resolve_workspace(db, actor, other.slug)
            for invalid in (
                replace(actor, tenant_id=other.id),
                replace(actor, user_id=uuid4()),
                replace(actor, session_id=None),
                replace(actor, session_id=uuid4()),
            ):
                with pytest.raises(ForbiddenError):
                    await resolve_workspace(db, invalid, tenant.slug)
            user.status = "inactive"
            with pytest.raises(ForbiddenError):
                await resolve_workspace(db, actor, tenant.slug)
            user.status = "active"
            tenant.status = "inactive"
            with pytest.raises(ForbiddenError):
                await resolve_workspace(db, actor, tenant.slug)
            tenant.status = "active"
            login.expires_at = now - timedelta(seconds=1)
            with pytest.raises(ForbiddenError):
                await resolve_workspace(db, actor, tenant.slug)
            login.expires_at = now + timedelta(hours=1)
            login.revoked_at = now
            with pytest.raises(ForbiddenError):
                await resolve_workspace(db, actor, tenant.slug)
    finally:
        await engine.dispose()
