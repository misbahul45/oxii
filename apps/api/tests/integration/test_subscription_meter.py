from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.core.errors import ForbiddenError
from oxii.infrastructure.llm.mock import MockReasoningProvider
from oxii.modules.billing.seed import seed_plans
from oxii.modules.billing.service import ensure_trial
from oxii.modules.copilot.subscription import SubscriptionMeter, require_embedding_access
from oxii.modules.orchestration.context import JobIdentity
from oxii.modules.workspaces.business_repository import BusinessOwnershipRepository
from oxii.modules.workspaces.models import WorkspaceMembership
from tests.integration.workspace_case import Shop

pytestmark = pytest.mark.integration


async def test_subscription_meter_requires_ownership_rights_and_quota() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            owner = await shop.actor("USER")
            member = await shop.actor("member")
            tenant = owner.tenant_id
            db.add(WorkspaceMembership(tenant_id=tenant, user_id=owner.user_id, role="USER"))
            await db.flush()
            factory = async_sessionmaker(
                await db.connection(),
                expire_on_commit=False,
                join_transaction_mode="create_savepoint",
            )
            await seed_plans(factory)
            meter = SubscriptionMeter(factory)
            resolver = meter.resolver(MockReasoningProvider())
            job = JobIdentity(uuid4(), owner.user_id, tenant)
            with pytest.raises(ForbiddenError):
                await resolver(job)
            await BusinessOwnershipRepository().create_ownership(
                db, tenant_id=tenant, owner_user_id=owner.user_id
            )
            await db.flush()
            with pytest.raises(ForbiddenError):
                await resolver(job)
            scoped = await meter.scope(db, tenant, owner.user_id)
            with pytest.raises(ForbiddenError):
                await require_embedding_access(scoped.ctx)
            await ensure_trial(db, tenant, datetime.now(UTC), actor_account_id=owner.user_id)
            await db.flush()
            scoped = await meter.scope(db, tenant, owner.user_id)
            await require_embedding_access(scoped.ctx)
            context = await resolver(job)
            assert "ai.run" in context.entitlements
            assert context.quota_remaining == 50
            assert context.business_slug == shop.tenant.slug
            member_job = JobIdentity(uuid4(), member.user_id, member.tenant_id)
            with pytest.raises(ForbiddenError):
                await resolver(member_job)
    finally:
        await engine.dispose()
