from datetime import date, timedelta
from uuid import NAMESPACE_URL, UUID, uuid5
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from oxii.modules.analytics.metrics import METRIC_CODE, read_revenue
from oxii.modules.workspace.operations import Context, Data


async def business_timezone(ctx: Context) -> str:
    settings = await ctx.get("settings", ctx.actor.tenant_id)
    timezone = settings.get("timezone")
    if not isinstance(timezone, str) or not timezone.strip():
        raise ValueError("Business timezone is not configured")
    try:
        ZoneInfo(timezone)
    except ZoneInfoNotFoundError as exc:
        raise ValueError("Unknown business timezone") from exc
    return timezone


def card_id(tenant_id: UUID, metric: str, start: date, end: date) -> UUID:
    return uuid5(
        NAMESPACE_URL,
        f"oxii/command-card/{tenant_id}/{metric}/{start.isoformat()}/{end.isoformat()}",
    )


async def period_summary(ctx: Context, timezone: str, start: date, end: date) -> Data:
    totals = await read_revenue(ctx, timezone)
    snapshots = await ctx.find("metric_snapshots")
    by_day: dict[str, Data] = {}
    for snapshot in snapshots:
        if snapshot.get("metric", METRIC_CODE) != METRIC_CODE:
            continue
        period_start = snapshot.get("period_start")
        if isinstance(period_start, str):
            by_day[period_start] = snapshot
    days: list[Data] = []
    value = 0
    source_version = 1
    complete = True
    day = start
    while day < end:
        matched = by_day.get(day.isoformat())
        if (
            matched is not None
            and matched.get("period_end") == (day + timedelta(days=1)).isoformat()
        ):
            day_value = int(matched["value"])
            day_source = "metric_snapshots"
            day_version = int(matched["source_version"])
            source_version = max(source_version, day_version)
        else:
            complete = False
            day_value = totals.get(day, 0)
            day_source = "orders"
            day_version = 1
        value += day_value
        days.append(
            {
                "day": day.isoformat(),
                "value": day_value,
                "source": day_source,
                "source_version": day_version,
            }
        )
        day += timedelta(days=1)
    return {
        "value": value,
        "days": days,
        "source": "metric_snapshots" if complete else "orders",
        "source_version": source_version,
    }
