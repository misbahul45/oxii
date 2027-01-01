from datetime import date
from uuid import NAMESPACE_URL, uuid5

from oxii.modules.analytics.metrics import CURRENCY, METRIC_CODE
from oxii.modules.insights.common import business_timezone, period_summary
from oxii.modules.workspace.operations import Command, Context, Data


class ComparePeriods(Command):
    baseline_start: date
    baseline_end: date
    current_start: date
    current_end: date

    async def apply(self, ctx: Context) -> Data:
        ctx.require("owner")
        if (
            self.baseline_start >= self.baseline_end
            or self.current_start >= self.current_end
            or (self.baseline_end - self.baseline_start) != (self.current_end - self.current_start)
        ):
            raise ValueError("Periods are not comparable")
        timezone = await business_timezone(ctx)
        baseline = await period_summary(ctx, timezone, self.baseline_start, self.baseline_end)
        current = await period_summary(ctx, timezone, self.current_start, self.current_end)
        comparison_id = uuid5(
            NAMESPACE_URL,
            f"oxii/period-comparison/{ctx.actor.tenant_id}"
            f"/{self.baseline_start.isoformat()}/{self.baseline_end.isoformat()}"
            f"/{self.current_start.isoformat()}/{self.current_end.isoformat()}",
        )
        record: Data = {
            "comparison_id": str(comparison_id),
            "status": "compared",
            "metric": METRIC_CODE,
            "currency": CURRENCY,
            "timezone": timezone,
            "baseline": {
                "period_start": self.baseline_start.isoformat(),
                "period_end": self.baseline_end.isoformat(),
                "value": baseline["value"],
                "source": baseline["source"],
                "source_version": baseline["source_version"],
            },
            "current": {
                "period_start": self.current_start.isoformat(),
                "period_end": self.current_end.isoformat(),
                "value": current["value"],
                "source": current["source"],
                "source_version": current["source_version"],
            },
            "change": current["value"] - baseline["value"],
        }
        await ctx.put("period_comparisons", comparison_id, record)
        return record
