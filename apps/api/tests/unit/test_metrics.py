from datetime import UTC, date, datetime
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import ValidationError

from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity
from oxii.modules.analytics.metrics import ComputeMetric

TENANT = uuid4()
OWNER = Identity(uuid4(), TENANT, "owner@example.test", "owner", "session", uuid4())
ANALYST = Identity(uuid4(), TENANT, "analyst@example.test", "analyst", "session", uuid4())
NOW = datetime(2026, 1, 3, 0, 0, tzinfo=UTC)
DAY = date(2026, 1, 2)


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
    status="fulfilled", fulfilled_at=datetime(2026, 1, 1, 17, 0, tzinfo=UTC), total=25000
):
    return SimpleNamespace(id=uuid4(), status=status, fulfilled_at=fulfilled_at, total_amount=total)


def context(actor=ANALYST, rows=(), settings="default", records=None):
    if settings == "default":
        settings = {"timezone": "Asia/Jakarta"}
    return FakeContext(actor, rows=rows, settings=settings, records=records)


async def test_compute_metric_sums_fulfilled_orders_in_business_day() -> None:
    cancelled = order_row(status="cancelled", fulfilled_at=None, total=999000)
    ctx = context(rows=[order_row(total=25000), order_row(total=5000), cancelled])
    result = await ComputeMetric(workspace_slug="shop", day=DAY).apply(ctx)
    assert result["value"] == 30000
    assert result["status"] == "computed"
    assert result["day"] == "2026-01-02"
    assert result["timezone"] == "Asia/Jakarta"
    assert result["currency"] == "IDR"
    assert result["tenant_id"] == str(TENANT)
    assert isinstance(result["metric_id"], str) and result["source_version"] >= 1
    stored = [v for (kind, _), v in ctx.records.items() if kind == "metric_snapshots"]
    assert stored == [result]
    tenant_params = ctx.db.calls[0][1]
    assert tenant_params == {"tenant_id": TENANT}


async def test_compute_metric_excludes_orders_outside_the_business_day() -> None:
    other_day = order_row(fulfilled_at=datetime(2026, 1, 1, 16, 59, tzinfo=UTC), total=70000)
    ctx = context(rows=[other_day])
    result = await ComputeMetric(workspace_slug="shop", day=DAY).apply(ctx)
    assert result["value"] == 0


async def test_compute_metric_fails_explicitly_when_fulfilled_has_no_date() -> None:
    ctx = context(rows=[order_row(fulfilled_at=None)])
    with pytest.raises(ValueError, match="Fulfillment requires a timezone-aware timestamp"):
        await ComputeMetric(workspace_slug="shop", day=DAY).apply(ctx)
    assert not any(kind == "metric_snapshots" for kind, _ in ctx.records)


async def test_compute_metric_blocked_without_business_timezone() -> None:
    for settings in (None, {}, {"timezone": ""}, {"timezone": "Unknown/Zone"}):
        ctx = context(rows=[order_row()], settings=settings)
        with pytest.raises((ValueError, ForbiddenError)):
            await ComputeMetric(workspace_slug="shop", day=DAY).apply(ctx)
        assert not any(kind == "metric_snapshots" for kind, _ in ctx.records)


async def test_compute_metric_rejects_unauthorized_actor() -> None:
    member = Identity(uuid4(), TENANT, "member@example.test", "member", "session", uuid4())
    with pytest.raises(ForbiddenError):
        await ComputeMetric(workspace_slug="shop", day=DAY).apply(context(actor=member))
    other_tenant = Identity(uuid4(), uuid4(), "x@example.test", "analyst", "session", uuid4())
    with pytest.raises(ForbiddenError):
        await ComputeMetric(workspace_slug="shop", day=DAY).apply(context(actor=other_tenant))


def test_compute_metric_forbids_unknown_fields() -> None:
    with pytest.raises(ValidationError):
        ComputeMetric(workspace_slug="shop", day=DAY, unexpected=True)
