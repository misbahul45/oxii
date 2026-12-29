from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


@dataclass(frozen=True, slots=True)
class OrderSnapshot:
    order_id: UUID
    tenant_id: UUID
    fulfilled_at: datetime | None
    currency: str
    total_amount: int
    version: int
    status: str


def revenue_by_day(
    orders: Iterable[OrderSnapshot], *, tenant_id: UUID, timezone: str, currency: str
) -> dict[date, int]:
    if not timezone or not currency.strip():
        raise ValueError("Business timezone and currency are required")
    try:
        zone = ZoneInfo(timezone)
    except ZoneInfoNotFoundError as exc:
        raise ValueError("Unknown business timezone") from exc

    latest: dict[UUID, OrderSnapshot] = {}
    for order in orders:
        if order.tenant_id != tenant_id or order.currency != currency:
            raise ValueError("Order outside metric scope")
        if order.status not in {"draft", "confirmed", "cancelled", "fulfilled"}:
            raise ValueError("Unknown order status")
        if order.version < 1 or order.total_amount < 0:
            raise ValueError("Invalid order version or amount")
        if order.status == "fulfilled" and (
            order.fulfilled_at is None or order.fulfilled_at.utcoffset() is None
        ):
            raise ValueError("Fulfillment requires a timezone-aware timestamp")
        previous = latest.get(order.order_id)
        if previous and order.version <= previous.version and order != previous:
            raise ValueError("Stale or conflicting order revision")
        latest[order.order_id] = order

    totals: dict[date, int] = {}
    for order in latest.values():
        if order.status == "fulfilled" and order.fulfilled_at is not None:
            day = order.fulfilled_at.astimezone(zone).date()
            totals[day] = totals.get(day, 0) + order.total_amount
    return totals


def daily_revenue(
    orders: Iterable[OrderSnapshot], *, tenant_id: UUID, day: date, timezone: str, currency: str
) -> int:
    return revenue_by_day(orders, tenant_id=tenant_id, timezone=timezone, currency=currency).get(
        day, 0
    )
