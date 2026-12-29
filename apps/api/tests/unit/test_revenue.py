from dataclasses import replace
from datetime import UTC, date, datetime
from uuid import uuid4

import pytest

from oxii.modules.analytics.revenue import OrderSnapshot, daily_revenue

TENANT = uuid4()
ORDER = OrderSnapshot(
    uuid4(), TENANT, datetime(2026, 1, 1, 17, tzinfo=UTC), "IDR", 25000, 1, "fulfilled"
)


def revenue(*orders: OrderSnapshot, zone: str = "Asia/Jakarta") -> int:
    return daily_revenue(
        orders, tenant_id=TENANT, day=date(2026, 1, 2), timezone=zone, currency="IDR"
    )


def test_revenue_uses_local_day_and_latest_version_once() -> None:
    yesterday = replace(
        ORDER, order_id=uuid4(), fulfilled_at=datetime(2026, 1, 1, 16, 59, tzinfo=UTC)
    )
    assert revenue(yesterday, ORDER, ORDER) == 25000
    cancelled = replace(ORDER, version=2, status="cancelled", fulfilled_at=None)
    assert revenue(ORDER, cancelled) == 0
    with pytest.raises(ValueError):
        revenue(cancelled, ORDER)
    with pytest.raises(ValueError):
        revenue(ORDER, replace(ORDER, total_amount=1))


@pytest.mark.parametrize(
    "invalid",
    [
        replace(ORDER, tenant_id=uuid4()),
        replace(ORDER, currency="USD"),
        replace(ORDER, fulfilled_at=None),
        replace(ORDER, fulfilled_at=datetime(2026, 1, 2)),
        replace(ORDER, status="unknown"),
        replace(ORDER, version=0),
        replace(ORDER, total_amount=-1),
    ],
)
def test_invalid_source_prevents_partial_totals(invalid: OrderSnapshot) -> None:
    with pytest.raises(ValueError):
        revenue(ORDER, replace(invalid, order_id=uuid4()))


@pytest.mark.parametrize("zone", ["", "Unknown/Zone"])
def test_missing_business_timezone_blocks_computation(zone: str) -> None:
    with pytest.raises(ValueError):
        revenue(zone=zone)
