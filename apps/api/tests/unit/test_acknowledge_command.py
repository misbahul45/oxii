from datetime import UTC, datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity
from oxii.modules.signals.acknowledge import Acknowledge

TENANT = uuid4()
OWNER = Identity(uuid4(), TENANT, "owner@example.test", "owner", "session", uuid4())
NOW = datetime(2026, 1, 16, 12, 0, tzinfo=UTC)
ALERT = uuid4()


@pytest.fixture(autouse=True)
def fresh_evidence(monkeypatch):
    async def calculate(self, ctx):
        return await ctx.get("alerts", ALERT)

    monkeypatch.setattr("oxii.modules.signals.review.ReviewSignal.calculate", calculate)


class FakeContext:
    def __init__(self, actor, records=None, now=NOW):
        self.db = None
        self.actor = actor
        self.now = now
        self.records = dict(records or {})

    def require(self, *roles):
        if self.actor.role not in roles:
            raise ForbiddenError()

    async def get(self, kind, key):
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


def reviewed_alert(**overrides):
    record = {
        "alert_id": str(ALERT),
        "tenant_id": str(TENANT),
        "metric_id": str(uuid4()),
        "status": "reviewed",
        "evidence_version": 3,
        "baseline_start": "2026-01-01",
        "baseline_end": "2026-01-08",
        "current_start": "2026-01-08",
        "current_end": "2026-01-15",
        "baseline_value": 70000,
        "current_value": 30000,
        "change": -40000,
    }
    record.update(overrides)
    return record


def context(actor=OWNER, records=None):
    return FakeContext(actor, records=records)


async def test_acknowledge_records_status_reason_actor_and_time() -> None:
    ctx = context(records={("alerts", ALERT): reviewed_alert()})
    result = await Acknowledge(
        workspace_slug="shop", alert_id=ALERT, expected_version=3, reason="  Reviewed  "
    ).apply(ctx)
    assert result["alert_id"] == str(ALERT)
    assert result["status"] == "acknowledged"
    assert result["reason"] == "Reviewed"
    assert result["actor_id"] == str(OWNER.user_id)
    assert result["recorded_at"] == NOW.isoformat()
    assert result["evidence_version"] == 3
    stored = ctx.records[("alerts", ALERT)]
    assert stored["status"] == "acknowledged"
    assert stored["recorded_at"] == NOW.isoformat()


async def test_acknowledge_is_idempotent_for_same_evidence_and_reason() -> None:
    ctx = context(records={("alerts", ALERT): reviewed_alert()})
    command = Acknowledge(
        workspace_slug="shop", alert_id=ALERT, expected_version=3, reason="Reviewed"
    )
    first = await command.apply(ctx)
    second = await command.apply(ctx)
    assert second == first
    history = [v for (kind, _), v in ctx.records.items() if kind == "signal_acknowledgement"]
    assert history == [ctx.records[("alerts", ALERT)]]


async def test_acknowledge_rejects_stale_version_closed_or_missing_alert() -> None:
    ctx = context(records={("alerts", ALERT): reviewed_alert()})
    with pytest.raises(ValueError, match="Refresh the evidence"):
        await Acknowledge(
            workspace_slug="shop", alert_id=ALERT, expected_version=2, reason="Reviewed"
        ).apply(ctx)
    with pytest.raises(ForbiddenError):
        await Acknowledge(
            workspace_slug="shop", alert_id=uuid4(), expected_version=3, reason="Reviewed"
        ).apply(ctx)
    closed = context(records={("alerts", ALERT): reviewed_alert(status="closed")})
    with pytest.raises(ValueError, match="Expected reviewed state"):
        await Acknowledge(
            workspace_slug="shop", alert_id=ALERT, expected_version=3, reason="Reviewed"
        ).apply(closed)
    assert ctx.records[("alerts", ALERT)]["status"] == "reviewed"


async def test_acknowledge_rejects_blank_reason_and_unauthorized_actor() -> None:
    with pytest.raises(ValidationError):
        Acknowledge(workspace_slug="shop", alert_id=ALERT, expected_version=3, reason="   ")
    viewer = Identity(uuid4(), TENANT, "viewer@example.test", "viewer", "session", uuid4())
    with pytest.raises(ForbiddenError):
        await Acknowledge(
            workspace_slug="shop", alert_id=ALERT, expected_version=3, reason="Reviewed"
        ).apply(context(actor=viewer))
    other_tenant = Identity(uuid4(), uuid4(), "x@example.test", "owner", "session", uuid4())
    with pytest.raises(ForbiddenError):
        await Acknowledge(
            workspace_slug="shop", alert_id=ALERT, expected_version=3, reason="Reviewed"
        ).apply(context(actor=other_tenant))


def test_acknowledge_forbids_unknown_fields() -> None:
    with pytest.raises(ValidationError):
        Acknowledge(workspace_slug="shop", alert_id=ALERT, expected_version=3, reason="ok", extra=1)
