from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.core.errors import ForbiddenError, IdempotencyConflictError
from oxii.core.security import Identity
from oxii.modules.accounts.models import Tenant, User
from oxii.modules.audit.models import AuditLog
from oxii.modules.auth.models import AuthSession
from oxii.modules.workspace.operations import ConfigureWorkspace, perform

pytestmark = pytest.mark.integration


async def test_operation_rechecks_role_on_retry_and_audits_once() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            tenant = Tenant(name="Shop", slug=str(uuid4()))
            db.add(tenant)
            await db.flush()
            now = datetime.now(UTC)
            user = User(
                tenant_id=tenant.id,
                email=f"{uuid4()}@example.test",
                role="owner",
                email_verified_at=now,
                password_hash="unused",
            )
            db.add(user)
            await db.flush()
            login = AuthSession(
                user_id=user.id, tenant_id=tenant.id, expires_at=now + timedelta(hours=1)
            )
            db.add(login)
            await db.flush()
            actor = Identity(user.id, tenant.id, user.email, "owner", "session", login.id)
            cmd = ConfigureWorkspace(workspace_slug=tenant.slug, timezone="Asia/Jakarta")
            key = str(uuid4())
            result = await perform(db, actor, cmd, key)
            assert result["timezone"] == "Asia/Jakarta"
            assert await perform(db, actor, cmd, key) == result
            with pytest.raises(IdempotencyConflictError):
                await perform(db, actor, cmd.model_copy(update={"timezone": "UTC"}), key)
            user.role = "member"
            await db.flush()
            with pytest.raises(ForbiddenError):
                await perform(db, actor, cmd, key)
            assert (
                await db.scalar(
                    select(func.count())
                    .select_from(AuditLog)
                    .where(AuditLog.tenant_id == tenant.id)
                )
                == 1
            )
    finally:
        await engine.dispose()
