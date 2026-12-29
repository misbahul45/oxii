from dataclasses import dataclass
from datetime import date
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


@dataclass(frozen=True, slots=True)
class Metric:
    tenant_id: UUID
    metric_id: UUID
    start: date
    end: date
    currency: str
    timezone: str
    value: int
    source_version: int


@dataclass(frozen=True, slots=True)
class Decline:
    baseline: Metric
    current: Metric

    @property
    def change(self) -> int:
        return self.current.value - self.baseline.value


def detect_decline(tenant_id: UUID, baseline: Metric | None, current: Metric) -> Decline | None:
    if baseline is None:
        raise ValueError("A comparison period is required")
    if (
        baseline.tenant_id != tenant_id
        or current.tenant_id != tenant_id
        or baseline.metric_id != current.metric_id
        or not current.currency.strip()
        or baseline.currency != current.currency
        or baseline.timezone != current.timezone
        or baseline.start >= baseline.end
        or baseline.end > current.start
        or baseline.end - baseline.start != current.end - current.start
        or min(baseline.source_version, current.source_version) < 1
        or min(baseline.value, current.value) < 0
    ):
        raise ValueError("Revenue periods are not comparable")
    try:
        ZoneInfo(current.timezone)
    except ZoneInfoNotFoundError as exc:
        raise ValueError("Unknown business timezone") from exc
    return Decline(baseline, current) if current.value < baseline.value else None
