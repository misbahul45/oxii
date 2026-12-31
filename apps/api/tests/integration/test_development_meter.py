from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.core.errors import ForbiddenError
from oxii.modules.copilot.development import DevelopmentMeter
from oxii.modules.orchestration.usage import UsageOperation
from tests.integration.workspace_case import Shop

pytestmark = pytest.mark.integration


async def test_real_development_usage_is_scoped_and_bounded() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            owner = await shop.actor("owner")
            member = await shop.actor("member")
            factory = async_sessionmaker(
                await db.connection(),
                expire_on_commit=False,
                join_transaction_mode="create_savepoint",
            )
            meter = DevelopmentMeter(factory, shop.tenant.slug, 1)
            operation = UsageOperation(owner.tenant_id, owner.user_id, "chat:test", "test")
            with pytest.raises(ForbiddenError):
                await DevelopmentMeter(factory, "other", 1).reserve(operation)
            with pytest.raises(ForbiddenError):
                await meter.reserve(UsageOperation(owner.tenant_id, member.user_id, "a", "a"))
            first = await meter.reserve(operation)
            assert first.status == "RESERVED"
            assert (await meter.reserve(operation)).status == "DUPLICATE"
            assert await meter.finish(first, "COMMITTED")
            assert not await meter.finish(first, "FAILED")
            second = UsageOperation(owner.tenant_id, owner.user_id, str(uuid4()), "test")
            assert (await meter.reserve(second)).status == "REJECTED"
    finally:
        await engine.dispose()
