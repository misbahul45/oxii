from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.core.errors import ForbiddenError
from oxii.modules.actions.policy import SetPolicy
from oxii.modules.actions.propose import Propose
from oxii.modules.copilot.access import chat_context
from oxii.modules.copilot.approval import accept, pending, with_receipts
from oxii.modules.copilot.ledger import append, read, start
from oxii.modules.execution.execute import Execute
from oxii.modules.foundation.models import Product, ProductPrice
from tests.integration.workspace_case import Shop

pytestmark = pytest.mark.integration


async def test_approval_is_bound_to_displayed_run_and_never_executes():
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            await shop.run("owner", SetPolicy, expected_version=0, threshold=10000)
            product = Product(tenant_id=shop.tenant.id, sku="KOPI", name="Kopi")
            db.add(product)
            await db.flush()
            db.add(
                ProductPrice(
                    tenant_id=shop.tenant.id,
                    product_id=product.id,
                    amount=18000,
                    effective_at=datetime.now(UTC) - timedelta(days=1),
                )
            )
            await db.flush()
            proposal = await shop.run(
                "manager",
                Propose,
                product_id=product.id,
                amount=15000,
                reason="Promo",
                expected_version=1,
            )
            ctx = await chat_context(db, await shop.actor("owner"))
            cards = await pending(ctx)
            assert len(cards) == 1 and cards[0]["amount"] == 15000
            run = uuid4()
            await start(ctx, run, uuid4(), "Tampilkan usulan harga")
            await append(ctx, run, "approval.requested", {"items": cards})
            await append(ctx, run, "run.completed", {})
            with pytest.raises(ForbiddenError):
                await accept(ctx, run, uuid4())
            key = UUID(proposal["action_id"])
            result = await accept(ctx, run, key)
            assert result["status"] == "approved"
            assert (await ctx.get("product_price", product.id))["amount"] == 18000
            assert await pending(ctx) == []
            assert await accept(ctx, run, key) == result
            receipt = await shop.run("operator", Execute, action_id=key)
            assert receipt["status"] == "completed"
            view = await with_receipts(ctx, await read(ctx, run))
            assert view["decisions"][str(key)]["status"] == "executed"
            assert view["decisions"][str(key)]["execution_id"] == receipt["execution_id"]
    finally:
        await engine.dispose()
