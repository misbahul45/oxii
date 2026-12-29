from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.core.errors import ForbiddenError
from oxii.modules.actions.approve import Approve
from oxii.modules.actions.cancel import Cancel
from oxii.modules.actions.policy import SetPolicy
from oxii.modules.actions.propose import Propose
from oxii.modules.execution.execute import Execute
from oxii.modules.execution.retry import Retry
from oxii.modules.foundation.models import Product, ProductPrice
from oxii.modules.jobs.models import Job
from oxii.modules.workspace.operations import Context
from tests.integration.workspace_case import shop_factory as shop_factory

pytestmark = pytest.mark.integration


async def test_approval_changes_price_only_once_and_retry_preserves_completed_effects(
    shop_factory,
) -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = shop_factory(db)
            await shop.run("owner", SetPolicy, expected_version=0, threshold=20000)
            tenant = shop.tenant.id
            product = Product(tenant_id=tenant, sku="COF", name="Coffee")
            db.add(product)
            await db.flush()
            now = datetime.now(UTC)
            db.add(
                ProductPrice(
                    tenant_id=tenant,
                    product_id=product.id,
                    amount=18000,
                    effective_at=now - timedelta(days=1),
                )
            )
            await db.flush()
            args = dict(product_id=product.id, amount=15000, reason="Promo", expected_version=1)
            cancelled = await shop.run("manager", Propose, **args)
            cancel = dict(action_id=cancelled["action_id"], expected_version=1, reason="Typo")
            assert (await shop.run("manager", Cancel, **cancel))["status"] == "cancelled"
            with pytest.raises(ValueError):
                await shop.run("operator", Execute, action_id=cancelled["action_id"])
            proposal = await shop.run("manager", Propose, **args)
            action_id = proposal["action_id"]
            with pytest.raises(ForbiddenError):
                await shop.run("manager", Approve, action_id=action_id, expected_version=1)
            await shop.run("approver", Approve, action_id=action_id, expected_version=1)
            key = str(uuid4())
            result = await shop.run("operator", Execute, action_id=action_id, key=key)
            assert result == await shop.run("operator", Execute, action_id=action_id, key=key)
            with pytest.raises(ValueError):
                await shop.run("operator", Execute, action_id=action_id)
            ctx = Context(db, await shop.actor("operator"), now)
            execution = UUID(result["execution_id"])
            job = await db.get(Job, execution)
            assert job and job.status == "completed" and job.tenant_id == tenant
            row = await ctx.get("execution", execution)
            failed = {
                "step_id": str(uuid4()),
                "name": "verify_price",
                "status": "failed",
                "attempts": 1,
                "max_attempts": 3,
                "lease_until": None,
            }
            row["steps"].append(failed)
            row["status"] = "failed"
            await ctx.put("execution", execution, row)
            retry = await shop.run("operator", Retry, execution_id=execution)
            assert retry["steps"][0] == result["steps"][0]
            assert retry["steps"][1]["status"] == "completed"
            assert retry["steps"][1]["attempts"] == 2
            prices = await db.scalars(
                select(ProductPrice.amount)
                .where(ProductPrice.product_id == product.id)
                .order_by(ProductPrice.effective_at)
            )
            assert list(prices) == [18000, 15000]
    finally:
        await engine.dispose()
