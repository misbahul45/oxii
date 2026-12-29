import asyncio
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import func, select

from oxii.modules.actions.approve import Approve
from oxii.modules.actions.policy import SetPolicy
from oxii.modules.actions.propose import Propose
from oxii.modules.execution.execute import Execute
from oxii.modules.foundation.models import Product, ProductPrice
from oxii.modules.jobs.models import Job
from oxii.modules.workspace.operations import perform
from tests.integration.test_auth_lifecycle import auth_env as auth_env
from tests.integration.workspace_case import Shop

pytestmark = pytest.mark.integration


async def test_concurrent_execution_serializes_the_price_change(auth_env) -> None:
    factory = auth_env.session_factory
    async with factory.begin() as db:
        shop = Shop(db)
        await shop.run("owner", SetPolicy, threshold=100000, expected_version=0)
        tenant = shop.tenant.id
        product = Product(tenant_id=tenant, sku="Single", name="Coffee")
        db.add(product)
        await db.flush()
        db.add(
            ProductPrice(
                tenant_id=tenant,
                product_id=product.id,
                amount=100,
                effective_at=datetime.now(UTC) - timedelta(days=1),
            )
        )
        await db.flush()
        proposal = await shop.run(
            "manager", Propose, product_id=product.id, amount=200, reason="Test", expected_version=1
        )
        action = proposal["action_id"]
        await shop.run("approver", Approve, action_id=action, expected_version=1)
        actor = await shop.actor("operator")
        command = Execute(workspace_slug=shop.tenant.slug, action_id=action)
    key = str(uuid4())

    async def execute():
        async with factory.begin() as db:
            return await perform(db, actor, command, key)

    a, b = await asyncio.gather(execute(), execute())
    assert a == b
    async with factory.begin() as db:
        assert await db.scalar(select(func.count()).select_from(Job)) == 1
        assert await db.scalar(select(func.count()).select_from(ProductPrice)) == 2
        with pytest.raises(ValueError):
            await perform(db, actor, command, str(uuid4()))
