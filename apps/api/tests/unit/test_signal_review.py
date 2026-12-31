from datetime import UTC, date, datetime
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import ValidationError

from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity
from oxii.modules.signals.review import ReviewSignal

TENANT = uuid4()
OWNER = Identity(uuid4(), TENANT, "owner@example.test", "owner", "session", uuid4())
NOW = datetime(2026, 1, 16, 0, 0, tzinfo=UTC)
BASELINE = (date(2026, 1, 1), date(2026, 1, 8))
CURRENT = (date(2026, 1, 8), date(2026, 1, 15))


class FakeResult:
    def __init__(self, rows):
        self._rows = rows

    def all(self):
        return self._rows


class FakeDB:
    def __init__(self, rows):
        self._rows = rows
        self.calls = []

    async def execute(self, statement, params=None):
        self.calls.append((statement, params))
        return FakeResult(self._rows)


class FakeContext:
    def __init__(self, actor, rows=(), settings=None, records=None, now=NOW):
        self.db = FakeDB(list(rows))
        self.actor = actor
        self.now = now
        self._settings = settings
        self.records = dict(records or {})

    def require(self, *roles):
        if self.actor.role not in roles:
            raise ForbiddenError()

    async def get(self, kind, key):
        if kind == "settings" and self._settings is not None and key == TENANT:
            return self._settings
        record = self.records.get((kind, key))
        if record is None:
            raise ForbiddenError()
        return record

    async def find(self, kind, **filters):
        return [
            value
            for (record_kind, _), value in self.records.items()
            if record_kind == kind
            and all(str(value.get(name)) == expected for name, expected in filters.items())
        ]

    async def put(self, kind, key, value):
        self.records[(kind, key)] = value


def order_row(
    status="fulfilled", fulfilled_at=datetime(2026, 1, 2, 12, 0, tzinfo=UTC), total=10000
):
    return SimpleNamespace(id=uuid4(), status=status, fulfilled_at=fulfilled_at, total_amount=total)


def context(actor=OWNER, rows=(), settings="default", records=None):
    if settings == "default":
        settings = {"timezone": "Asia/Jakarta"}
    return FakeContext(actor, rows=rows, settings=settings, records=records)


def command(**overrides):
    params = {
        "workspace_slug": "shop",
        "baseline_start": BASELINE[0],
        "baseline_end": BASELINE[1],
        "current_start": CURRENT[0],
        "current_end": CURRENT[1],
    }
    params.update(overrides)
    return ReviewSignal(**params)


async def test_review_reports_baseline_value_and_decline() -> None:
    rows = [
        order_row(total=50000, fulfilled_at=datetime(2026, 1, 2, 12, 0, tzinfo=UTC)),
        order_row(total=20000, fulfilled_at=datetime(2026, 1, 5, 12, 0, tzinfo=UTC)),
        order_row(total=30000, fulfilled_at=datetime(2026, 1, 9, 12, 0, tzinfo=UTC)),
        order_row(status="cancelled", fulfilled_at=None, total=999000),
    ]
    ctx = context(rows=rows)
    result = await command().apply(ctx)
    assert result["status"] == "reviewed"
    assert result["baseline_value"] == 70000
    assert result["current_value"] == 30000
    assert result["change"] == -40000
    assert result["decline_bps"] == 5714
    await command().apply(ctx)
    history = [v for (kind, _), v in ctx.records.items() if kind == "signal_evidence"]
    assert len(history) == 1
    assert history[0]["baseline_version"] == result["baseline_version"]
    assert result["baseline_start"] == "2026-01-01"
    assert result["baseline_end"] == "2026-01-08"
    assert result["current_start"] == "2026-01-08"
    assert result["current_end"] == "2026-01-15"
    assert result["timezone"] == "Asia/Jakarta"
    assert result["currency"] == "IDR"
    assert result["tenant_id"] == str(TENANT)
    alerts = [v for (kind, _), v in ctx.records.items() if kind == "alerts"]
    assert len(alerts) == 1 and alerts[0]["alert_id"] == result["alert_id"]
    assert alerts[0]["evidence_version"] == result["evidence_version"]
    assert ctx.db.calls[0][1] == {"tenant_id": TENANT}


async def test_review_preserves_stored_versions_and_rejects_stale_periods() -> None:
    rows = [
        order_row(total=70000),
        order_row(total=30000, fulfilled_at=datetime(2026, 1, 9, 12, 0, tzinfo=UTC)),
    ]

    def stored(start, end, value, version):
        return {
            "metric_id": "m",
            "tenant_id": str(TENANT),
            "period_start": start,
            "period_end": end,
            "value": value,
            "source_version": version,
        }

    before_id, after_id = uuid4(), uuid4()
    records = {
        ("metric_snapshots", before_id): stored("2026-01-01", "2026-01-08", 70000, 5),
        ("metric_snapshots", after_id): stored("2026-01-08", "2026-01-15", 30000, 6),
    }
    ctx = context(rows=rows, records=records)
    result = await command().apply(ctx)
    assert result["evidence_version"] == 6

    daily = stored("2026-01-02", "2026-01-03", 999, 9)
    with pytest.raises(ValueError, match="Stale"):
        await command().apply(context(rows=rows, records={("metric_snapshots", uuid4()): daily}))
    daily["value"] = 70000
    corrected = await command().apply(
        context(rows=rows, records={("metric_snapshots", uuid4()): daily})
    )
    assert corrected["baseline_value"] == 70000

    stale = stored("2026-01-01", "2026-01-08", 1, 5)
    ctx = context(rows=rows, records={(("metric_snapshots", uuid4())): stale})
    with pytest.raises(ValueError, match=r"[Ss]tale"):
        await command().apply(ctx)


async def test_review_requires_nonempty_comparable_periods() -> None:
    current_only = [order_row(total=30000, fulfilled_at=datetime(2026, 1, 9, 12, 0, tzinfo=UTC))]
    with pytest.raises(ValueError, match=r"[Bb]aseline"):
        await command().apply(context(rows=current_only))
    rows = [
        order_row(total=70000),
        order_row(total=30000, fulfilled_at=datetime(2026, 1, 9, 12, 0, tzinfo=UTC)),
    ]
    with pytest.raises(ValueError):
        await command(current_end=date(2026, 1, 16)).apply(context(rows=rows))
    with pytest.raises(ValueError):
        await command(baseline_end=date(2026, 1, 9)).apply(context(rows=rows))


async def test_review_fails_when_no_decline_or_fulfillment_date_missing() -> None:
    up = [
        order_row(total=10000),
        order_row(total=90000, fulfilled_at=datetime(2026, 1, 9, 12, 0, tzinfo=UTC)),
    ]
    with pytest.raises(ValueError, match=r"[Dd]ecline"):
        await command().apply(context(rows=up))
    with pytest.raises(ValueError, match="Fulfillment requires a timezone-aware timestamp"):
        await command().apply(context(rows=[order_row(total=70000, fulfilled_at=None)]))


async def test_review_rejects_unauthorized_actor_and_missing_timezone() -> None:
    rows = [
        order_row(total=70000),
        order_row(total=30000, fulfilled_at=datetime(2026, 1, 9, 12, 0, tzinfo=UTC)),
    ]
    member = Identity(uuid4(), TENANT, "member@example.test", "member", "session", uuid4())
    with pytest.raises(ForbiddenError):
        await command().apply(context(actor=member, rows=rows))
    with pytest.raises((ValueError, ForbiddenError)):
        await command().apply(context(rows=rows, settings=None))
    with pytest.raises((ValueError, ForbiddenError)):
        await command().apply(context(rows=rows, settings={"timezone": "Unknown/Zone"}))


def test_review_forbids_unknown_fields() -> None:
    with pytest.raises(ValidationError):
        command(alert_id=uuid4())
