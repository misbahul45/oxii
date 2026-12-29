from datetime import date, timedelta
from typing import Any
from uuid import NAMESPACE_URL, UUID, uuid5

from sqlalchemy import text

from oxii.modules.analytics.revenue import OrderSnapshot, revenue_by_day
from oxii.modules.workspace.operations import Command, Context

CURRENCY = "IDR"
METRIC_CODE = "daily_fulfilled_revenue"

ORDERS_TOTALS_SQL = text(
    """
    SELECT o.id AS id,
           o.status AS status,
           o.fulfilled_at AS fulfilled_at,
           COALESCE(SUM(oi.quantity * oi.unit_price), 0) AS total_amount
    FROM orders o
    LEFT JOIN order_items oi ON oi.tenant_id = o.tenant_id AND oi.order_id = o.id
    WHERE o.tenant_id = :tenant_id
    GROUP BY o.id, o.status, o.fulfilled_at
    """
)


def metric_snapshot_id(tenant_id: UUID, day: date) -> UUID:
    return uuid5(NAMESPACE_URL, f"oxii/metric/{METRIC_CODE}/{tenant_id}/{day.isoformat()}")


async def read_revenue(ctx: Context, timezone: str) -> dict[date, int]:
    rows = (await ctx.db.execute(ORDERS_TOTALS_SQL, {"tenant_id": ctx.actor.tenant_id})).all()
    orders = []
    for row in rows:
        amount = int(row.total_amount)
        if amount != row.total_amount:
            raise ValueError("An IDR order total must be an integer")
        orders.append(
            OrderSnapshot(
                row.id, ctx.actor.tenant_id, row.fulfilled_at, CURRENCY, amount, 1, row.status
            )
        )
    return revenue_by_day(
        orders, tenant_id=ctx.actor.tenant_id, timezone=timezone, currency=CURRENCY
    )


class ComputeMetric(Command):
    day: date

    async def apply(self, ctx: Context) -> dict[str, Any]:
        ctx.require("analyst", "owner")
        settings = await ctx.get("settings", ctx.actor.tenant_id)
        timezone = settings.get("timezone")
        if not isinstance(timezone, str) or not timezone.strip():
            raise ValueError("Business timezone is not configured")
        totals = await read_revenue(ctx, timezone)
        value = totals.get(self.day, 0)
        metric_id = metric_snapshot_id(ctx.actor.tenant_id, self.day)
        previous = await ctx.find("metric_snapshots", metric_id=str(metric_id))
        version = 1
        if previous:
            prior = previous[0]
            changed = prior["value"] != value or prior["timezone"] != timezone
            version = int(prior["source_version"]) + int(changed)
        result: dict[str, Any] = {
            "metric_id": str(metric_id),
            "metric": METRIC_CODE,
            "tenant_id": str(ctx.actor.tenant_id),
            "day": self.day.isoformat(),
            "period_start": self.day.isoformat(),
            "period_end": (self.day + timedelta(days=1)).isoformat(),
            "timezone": timezone,
            "currency": CURRENCY,
            "value": value,
            "source_version": version,
            "status": "computed",
        }
        await ctx.put("metric_snapshots", metric_id, result)
        return result
