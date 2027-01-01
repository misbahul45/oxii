from datetime import UTC, date, datetime
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.modules.analytics.metrics import ComputeMetric
from oxii.modules.foundation.models import Customer, Order, OrderItem, Product
from oxii.modules.signals.acknowledge import Acknowledge
from oxii.modules.signals.review import ReviewSignal
from oxii.modules.workspace.operations import ConfigureWorkspace
from tests.integration.workspace_case import shop_factory as shop_factory

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("role", ["owner", "USER"])
async def test_signal_uses_real_order_lines_and_rejects_changed_evidence(
    shop_factory, role
) -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = shop_factory(db)
            if role == "USER":
                await shop.provision_user()
            await shop.run(role, ConfigureWorkspace, timezone="Asia/Jakarta")
            tenant = shop.tenant.id
            customer = Customer(tenant_id=tenant, name="Buyer", code="B")
            product = Product(tenant_id=tenant, name="Coffee", sku="C")
            db.add_all([customer, product])
            await db.flush()
            args = dict(
                baseline_start="2026-01-01",
                baseline_end="2026-01-02",
                current_start="2026-01-02",
                current_end="2026-01-03",
            )
            with pytest.raises(ValueError):
                await shop.run(role, ReviewSignal, **args)
            for day, amount, status in [
                (1, 30000, "fulfilled"),
                (2, 90000, "cancelled"),
                (2, 20000, "fulfilled"),
            ]:
                order = Order(
                    tenant_id=tenant,
                    customer_id=customer.id,
                    reference=str(uuid4()),
                    status=status,
                    fulfilled_at=datetime(2026, 1, day, 11, tzinfo=UTC),
                )
                db.add(order)
                await db.flush()
                line = OrderItem(
                    tenant_id=tenant,
                    product_id=product.id,
                    order_id=order.id,
                    unit_price=amount,
                    quantity=1,
                )
                db.add(line)
                await db.flush()
            day = date(2026, 1, 2)
            metric = await shop.run("analyst" if role == "owner" else role, ComputeMetric, day=day)
            assert metric["value"] == 20000
            alert = await shop.run(role, ReviewSignal, **args)
            assert alert["change"] == -10000
            ack = dict(alert_id=alert["alert_id"], reason="Reviewed", expected_version=1)
            line.unit_price = 10000
            await db.flush()
            with pytest.raises(ValueError):
                await shop.run(role, Acknowledge, **ack)
            updated = await shop.run("analyst" if role == "owner" else role, ComputeMetric, day=day)
            assert updated["source_version"] == 2
            await shop.run(role, ReviewSignal, **args)
            with pytest.raises(ValueError):
                await shop.run(role, Acknowledge, **ack)
            ack["expected_version"] = 2
            assert (await shop.run(role, Acknowledge, **ack))["status"] == "acknowledged"
    finally:
        await engine.dispose()
