from datetime import date, timedelta

from oxii.modules.analytics.metrics import CURRENCY, METRIC_CODE
from oxii.modules.insights.common import business_timezone, card_id, period_summary
from oxii.modules.workspace.operations import Command, Context, Data


class SelectSummaryPeriod(Command):
    period_start: date
    period_end: date

    async def apply(self, ctx: Context) -> Data:
        ctx.require("owner")
        if self.period_start >= self.period_end:
            raise ValueError("Period is reversed")
        timezone = await business_timezone(ctx)
        summary = await period_summary(ctx, timezone, self.period_start, self.period_end)
        key = card_id(ctx.actor.tenant_id, METRIC_CODE, self.period_start, self.period_end)
        card: Data = {
            "card_id": str(key),
            "status": "visible",
            "metric": METRIC_CODE,
            "currency": CURRENCY,
            "timezone": timezone,
            "period_start": self.period_start.isoformat(),
            "period_end": self.period_end.isoformat(),
            "value": summary["value"],
            "source": summary["source"],
            "source_version": summary["source_version"],
            "days": summary["days"],
        }
        await ctx.put("command_center_cards", key, card)
        return card


class SaveSummaryPeriod(Command):
    period_start: date
    period_end: date
    metric: str = METRIC_CODE

    async def apply(self, ctx: Context) -> Data:
        ctx.require("owner")
        if self.period_start >= self.period_end:
            raise ValueError("Period is reversed")
        timezone = await business_timezone(ctx)
        snapshots = await ctx.find("metric_snapshots", metric=self.metric)
        covered: dict[str, Data] = {}
        for snapshot in snapshots:
            if snapshot.get("timezone") != timezone:
                continue
            period_start = snapshot.get("period_start")
            if isinstance(period_start, str):
                covered[period_start] = snapshot
        value = 0
        source_version = 1
        day = self.period_start
        while day < self.period_end:
            matched = covered.get(day.isoformat())
            if (
                matched is None
                or matched.get("period_end") != (day + timedelta(days=1)).isoformat()
            ):
                raise ValueError("Metric source is incomplete for the selected period")
            value += int(matched["value"])
            source_version = max(source_version, int(matched["source_version"]))
            day += timedelta(days=1)
        preference: Data = {
            "status": "saved",
            "period_start": self.period_start.isoformat(),
            "period_end": self.period_end.isoformat(),
            "timezone": timezone,
            "metric": self.metric,
            "currency": CURRENCY,
            "source": "metric_snapshots",
            "value": value,
            "source_version": source_version,
            "updated_at": ctx.now.isoformat(),
        }
        await ctx.put("summary_period", ctx.actor.tenant_id, preference)
        return preference
