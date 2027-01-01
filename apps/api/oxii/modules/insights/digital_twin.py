from datetime import date, timedelta
from uuid import NAMESPACE_URL, UUID, uuid5

from oxii.modules.analytics.metrics import CURRENCY, METRIC_CODE, metric_snapshot_id, read_revenue
from oxii.modules.insights.common import business_timezone
from oxii.modules.insights.repository import cash_position, stock_levels
from oxii.modules.workspace.operations import Command, Context, Data


def snapshot_id(tenant_id: UUID, day: date) -> UUID:
    return uuid5(NAMESPACE_URL, f"oxii/business-snapshot/{tenant_id}/{day.isoformat()}")


class FreezeBusinessSnapshot(Command):
    day: date

    async def apply(self, ctx: Context) -> Data:
        ctx.require("owner")
        timezone = await business_timezone(ctx)
        metric_id = metric_snapshot_id(ctx.actor.tenant_id, self.day)
        snapshots = await ctx.find("metric_snapshots", metric_id=str(metric_id))
        if not snapshots:
            raise ValueError("Metric snapshot for the day is missing")
        metric = snapshots[0]
        expected_end = (self.day + timedelta(days=1)).isoformat()
        if (
            metric.get("period_start") != self.day.isoformat()
            or metric.get("period_end") != expected_end
        ):
            raise ValueError("Metric comes from a different period")
        totals = await read_revenue(ctx, timezone)
        if int(metric["value"]) != totals.get(self.day, 0):
            raise ValueError("Metric snapshot is stale; recompute before freezing")
        key = snapshot_id(ctx.actor.tenant_id, self.day)
        previous = await ctx.find("business_snapshots", snapshot_id=str(key))
        version = 1 if not previous else int(previous[0].get("version", 1)) + 1
        record: Data = {
            "snapshot_id": str(key),
            "tenant_id": str(ctx.actor.tenant_id),
            "day": self.day.isoformat(),
            "cut_off": ctx.now.isoformat(),
            "timezone": timezone,
            "currency": CURRENCY,
            "metrics": [
                {
                    "metric": metric.get("metric", METRIC_CODE),
                    "metric_id": str(metric_id),
                    "value": int(metric["value"]),
                    "source_version": int(metric["source_version"]),
                    "period_start": metric["period_start"],
                    "period_end": metric["period_end"],
                }
            ],
            "cash_position": await cash_position(ctx.db, ctx.actor.tenant_id),
            "stock": await stock_levels(ctx.db, ctx.actor.tenant_id),
            "version": version,
            "status": "frozen",
        }
        await ctx.put("business_snapshots", key, record)
        return record


class CompareSnapshots(Command):
    baseline_id: UUID
    current_id: UUID

    async def apply(self, ctx: Context) -> Data:
        ctx.require("owner")
        baseline = await ctx.get("business_snapshots", self.baseline_id)
        current = await ctx.get("business_snapshots", self.current_id)
        base_metrics = {metric["metric"]: metric for metric in baseline["metrics"]}
        current_metrics = {metric["metric"]: metric for metric in current["metrics"]}
        if set(base_metrics) != set(current_metrics):
            raise ValueError("Metric definitions differ between snapshots")
        deltas: list[Data] = []
        for name in sorted(base_metrics):
            base_metric = base_metrics[name]
            current_metric = current_metrics[name]
            deltas.append(
                {
                    "metric": name,
                    "baseline_value": int(base_metric["value"]),
                    "current_value": int(current_metric["value"]),
                    "delta": int(current_metric["value"]) - int(base_metric["value"]),
                    "baseline_source_version": int(base_metric["source_version"]),
                    "current_source_version": int(current_metric["source_version"]),
                    "baseline_cut_off": baseline["cut_off"],
                    "current_cut_off": current["cut_off"],
                }
            )
        comparison_id = uuid5(
            NAMESPACE_URL,
            f"oxii/snapshot-comparison/{ctx.actor.tenant_id}/{self.baseline_id}/{self.current_id}",
        )
        record: Data = {
            "comparison_id": str(comparison_id),
            "status": "compared",
            "baseline": {
                "snapshot_id": baseline["snapshot_id"],
                "day": baseline["day"],
                "cut_off": baseline["cut_off"],
            },
            "current": {
                "snapshot_id": current["snapshot_id"],
                "day": current["day"],
                "cut_off": current["cut_off"],
            },
            "deltas": deltas,
        }
        await ctx.put("snapshot_comparisons", comparison_id, record)
        return record
