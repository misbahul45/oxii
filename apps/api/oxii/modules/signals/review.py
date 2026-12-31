from datetime import date
from typing import Any
from uuid import NAMESPACE_URL, UUID, uuid5
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from oxii.modules.analytics.metrics import CURRENCY, METRIC_CODE, read_revenue
from oxii.modules.signals.decline import Metric, detect_decline
from oxii.modules.workspace.operations import Command, Context


def metric_definition_id(tenant_id: UUID) -> UUID:
    return uuid5(NAMESPACE_URL, f"oxii/metric-definition/{METRIC_CODE}/{tenant_id}")


def alert_id_for(tenant_id: UUID, baseline: tuple[date, date], current: tuple[date, date]) -> UUID:
    return uuid5(
        NAMESPACE_URL,
        f"oxii/alert/revenue_decline/{tenant_id}"
        f"/{baseline[0].isoformat()}/{baseline[1].isoformat()}"
        f"/{current[0].isoformat()}/{current[1].isoformat()}",
    )


class ReviewSignal(Command):
    baseline_start: date
    baseline_end: date
    current_start: date
    current_end: date

    def _metric(
        self,
        ctx: Context,
        zone: ZoneInfo,
        totals: dict[date, int],
        snapshots: list[dict[str, Any]],
        start: date,
        end: date,
    ) -> tuple[Metric, int]:
        values = {day: amount for day, amount in totals.items() if start <= day < end}
        value = sum(values.values())
        source_version = 1
        for snapshot in snapshots:
            first = date.fromisoformat(snapshot["period_start"])
            last = date.fromisoformat(snapshot["period_end"])
            if not start <= first < last <= end:
                continue
            if first == start and last == end:
                expected = value
            elif (last - first).days == 1:
                expected = values.get(first, 0)
            else:
                continue
            if snapshot.get("timezone", zone.key) != zone.key or snapshot["value"] != expected:
                raise ValueError("Stale revenue period; recompute the metric before reviewing")
            source_version = max(source_version, int(snapshot["source_version"]))
        return Metric(
            tenant_id=ctx.actor.tenant_id,
            metric_id=metric_definition_id(ctx.actor.tenant_id),
            start=start,
            end=end,
            currency=CURRENCY,
            timezone=zone.key,
            value=value,
            source_version=source_version,
        ), len(values)

    async def calculate(self, ctx: Context) -> dict[str, Any]:
        ctx.require("owner")
        settings = await ctx.get("settings", ctx.actor.tenant_id)
        timezone = settings.get("timezone")
        if not isinstance(timezone, str) or not timezone.strip():
            raise ValueError("Business timezone is not configured")
        try:
            zone = ZoneInfo(timezone)
        except ZoneInfoNotFoundError as exc:
            raise ValueError("Unknown business timezone") from exc
        totals = await read_revenue(ctx, timezone)
        snapshots = await ctx.find("metric_snapshots")
        baseline, baseline_seen = self._metric(
            ctx, zone, totals, snapshots, self.baseline_start, self.baseline_end
        )
        if baseline_seen == 0:
            raise ValueError("Baseline comparison period is empty")
        current, _ = self._metric(
            ctx, zone, totals, snapshots, self.current_start, self.current_end
        )
        decline = detect_decline(ctx.actor.tenant_id, baseline, current)
        if decline is None:
            raise ValueError("No revenue decline detected")
        alert_id = alert_id_for(
            ctx.actor.tenant_id,
            (self.baseline_start, self.baseline_end),
            (self.current_start, self.current_end),
        )
        record: dict[str, Any] = {
            "alert_id": str(alert_id),
            "tenant_id": str(ctx.actor.tenant_id),
            "metric_id": str(baseline.metric_id),
            "status": "reviewed",
            "evidence_version": max(baseline.source_version, current.source_version),
            "baseline_version": baseline.source_version,
            "current_version": current.source_version,
            "baseline_start": self.baseline_start.isoformat(),
            "baseline_end": self.baseline_end.isoformat(),
            "current_start": self.current_start.isoformat(),
            "current_end": self.current_end.isoformat(),
            "baseline_value": baseline.value,
            "current_value": current.value,
            "change": decline.change,
            "decline_bps": -decline.change * 10000 // baseline.value,
            "timezone": timezone,
            "currency": CURRENCY,
        }
        prior = await ctx.find("alerts", alert_id=str(alert_id))
        if prior:
            old = prior[0]
            changed = any(
                old[field] != record[field]
                for field in (
                    "baseline_value",
                    "current_value",
                    "timezone",
                    "baseline_version",
                    "current_version",
                )
            )
            if not changed:
                return old
            record["evidence_version"] = max(
                record["evidence_version"], old["evidence_version"] + 1
            )
        return record

    async def apply(self, ctx: Context) -> dict[str, Any]:
        record = await self.calculate(ctx)
        alert_id = UUID(record["alert_id"])
        evidence_id = uuid5(alert_id, str(record["evidence_version"]))
        if record["status"] == "reviewed":
            await ctx.put("signal_evidence", evidence_id, dict(record))
        await ctx.put("alerts", alert_id, record)
        return record
