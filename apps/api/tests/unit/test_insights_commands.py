import re
from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace
from typing import Any
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity
from oxii.modules.analytics.metrics import METRIC_CODE, metric_snapshot_id
from oxii.modules.insights.analytics import ComparePeriods
from oxii.modules.insights.command_center import SaveSummaryPeriod, SelectSummaryPeriod
from oxii.modules.insights.digital_twin import CompareSnapshots, FreezeBusinessSnapshot
from oxii.modules.insights.finance import PostExpense, RecordIncome
from oxii.modules.insights.outcome import RecordOutcomeFeedback
from oxii.modules.insights.overview import read_insights
from oxii.modules.insights.sandbox import CompareScenarios, SimulatePriceChange

TENANT = uuid4()
OWNER = Identity(uuid4(), TENANT, "owner@example.test", "owner", "session", uuid4())
ANALYST = Identity(uuid4(), TENANT, "analyst@example.test", "analyst", "session", uuid4())
VIEWER = Identity(uuid4(), TENANT, "viewer@example.test", "viewer", "session", uuid4())
ACCOUNT = uuid4()
PRODUCT = uuid4()
NOW = datetime(2026, 1, 16, 12, 0, tzinfo=UTC)
SETTINGS = {"timezone": "Asia/Jakarta"}


class FakeResult:
    def __init__(self, rows=(), rowcount=1):
        self._rows = list(rows)
        self.rowcount = rowcount

    def all(self):
        return self._rows

    def scalar_one_or_none(self):
        if not self._rows:
            return None
        row = self._rows[0]
        return row[0] if isinstance(row, tuple) else row


class FakeDB:
    def __init__(self, tables=None, inserts=None):
        self.tables = dict(tables or {})
        self.inserts = dict(inserts or {})
        self.added: list[Any] = []
        self.calls: list[tuple[str, Any]] = []

    def _table(self, statement) -> str | None:
        text = str(statement)
        match = re.search(r"(?:FROM|INTO|UPDATE)\s+([a-z_]+)", text)
        if not match:
            return None
        table = match.group(1)
        if "JOIN" not in text.upper() and "sum(" in text.lower():
            return f"{table}:sum"
        return table

    async def execute(self, statement, params=None):
        text = str(statement)
        self.calls.append((text, params))
        if text.lstrip().upper().startswith("INSERT"):
            return FakeResult(rowcount=self.inserts.get(self._table(statement), 1))
        return FakeResult(rows=self.tables.get(self._table(statement), []))

    def add(self, obj):
        self.added.append(obj)

    async def flush(self):
        return None


class FakeContext:
    def __init__(self, actor=OWNER, db=None, settings=SETTINGS, records=None, now=NOW):
        self.db = db if db is not None else FakeDB()
        self.actor = actor
        self.now = now
        self._settings = settings
        self.records: dict[tuple[str, str], dict[str, Any]] = dict(records or {})

    def require(self, *roles):
        if self.actor.role not in roles:
            raise ForbiddenError()

    async def lookup(self, kind, key):
        if kind == "settings" and self._settings is not None and str(key) == str(TENANT):
            return dict(self._settings)
        return self.records.get((kind, str(key)))

    async def get(self, kind, key):
        if kind == "settings" and self._settings is not None and str(key) == str(TENANT):
            return dict(self._settings)
        record = self.records.get((kind, str(key)))
        if record is None:
            raise ForbiddenError()
        return dict(record)

    async def find(self, kind, **filters):
        return [
            dict(value)
            for (record_kind, _), value in self.records.items()
            if record_kind == kind
            and all(str(value.get(name)) == str(expected) for name, expected in filters.items())
        ]

    async def put(self, kind, key, value):
        self.records[(kind, str(key))] = dict(value)


def order_row(
    status="fulfilled", fulfilled_at=datetime(2026, 1, 10, 12, 0, tzinfo=UTC), total=25000
):
    return SimpleNamespace(id=uuid4(), status=status, fulfilled_at=fulfilled_at, total_amount=total)


def snapshot_record(
    day: date, value: int, version: int = 1, period_end: date | None = None
) -> dict[str, Any]:
    metric_id = metric_snapshot_id(TENANT, day)
    return {
        ("metric_snapshots", str(metric_id)): {
            "metric_id": str(metric_id),
            "metric": METRIC_CODE,
            "tenant_id": str(TENANT),
            "day": day.isoformat(),
            "period_start": day.isoformat(),
            "period_end": (period_end or day + timedelta(days=1)).isoformat(),
            "timezone": "Asia/Jakarta",
            "currency": "IDR",
            "value": value,
            "source_version": version,
            "status": "computed",
        }
    }


def context(actor=OWNER, rows=(), tables=None, inserts=None, settings=SETTINGS, records=None):
    db = FakeDB(tables=tables, inserts=inserts)
    if rows:
        db.tables["orders"] = list(rows)
    return FakeContext(actor, db=db, settings=settings, records=records)


def account_row():
    return SimpleNamespace(id=ACCOUNT, tenant_id=TENANT, code="CASH", name="Cash drawer")


def product_records(price=18000, version=2, active=True):
    return {
        ("product", str(PRODUCT)): {"id": str(PRODUCT), "sku": "COF", "name": "Coffee"},
        ("product_price", str(PRODUCT)): {
            "tenant_id": str(TENANT),
            "amount": price,
            "version": version,
            "active": active,
        },
    }


# ---------------------------------------------------------------- command center


async def test_select_summary_period_returns_card_with_period_and_source() -> None:
    records = {}
    records.update(snapshot_record(date(2026, 1, 10), 25000, version=3))
    records.update(snapshot_record(date(2026, 1, 11), 5000, version=2))
    ctx = context(rows=[order_row(total=25000), order_row(total=5000)], records=records)
    result = await SelectSummaryPeriod(
        workspace_slug="shop", period_start=date(2026, 1, 10), period_end=date(2026, 1, 12)
    ).apply(ctx)
    assert result["status"] == "visible"
    assert result["period_start"] == "2026-01-10"
    assert result["period_end"] == "2026-01-12"
    assert result["timezone"] == "Asia/Jakarta"
    assert result["currency"] == "IDR"
    assert result["metric"] == METRIC_CODE
    assert result["source"] == "metric_snapshots"
    assert result["source_version"] == 3
    assert result["value"] == 30000
    assert [day["day"] for day in result["days"]] == ["2026-01-10", "2026-01-11"]
    stored = await ctx.find("command_center_cards")
    assert stored == [result]


async def test_select_summary_period_falls_back_to_orders_when_snapshots_missing() -> None:
    ctx = context(rows=[order_row(total=25000), order_row(status="cancelled", total=999000)])
    result = await SelectSummaryPeriod(
        workspace_slug="shop", period_start=date(2026, 1, 10), period_end=date(2026, 1, 11)
    ).apply(ctx)
    assert result["value"] == 25000
    assert result["source"] == "orders"
    assert result["days"][0]["source"] == "orders"


async def test_select_summary_period_rejects_reversed_period_without_side_effects() -> None:
    ctx = context(rows=[order_row()])
    with pytest.raises(ValueError, match="reversed"):
        await SelectSummaryPeriod(
            workspace_slug="shop", period_start=date(2026, 1, 12), period_end=date(2026, 1, 10)
        ).apply(ctx)
    assert await ctx.find("command_center_cards") == []


async def test_select_summary_period_requires_business_timezone() -> None:
    for settings in (None, {}, {"timezone": ""}):
        ctx = context(rows=[order_row()], settings=settings)
        with pytest.raises((ValueError, ForbiddenError)):
            await SelectSummaryPeriod(
                workspace_slug="shop", period_start=date(2026, 1, 10), period_end=date(2026, 1, 11)
            ).apply(ctx)
        assert await ctx.find("command_center_cards") == []


async def test_select_summary_period_rejects_unauthorized_role() -> None:
    ctx = context(actor=VIEWER, rows=[order_row()])
    with pytest.raises(ForbiddenError):
        await SelectSummaryPeriod(
            workspace_slug="shop", period_start=date(2026, 1, 10), period_end=date(2026, 1, 11)
        ).apply(ctx)


async def test_save_summary_period_persists_preference_with_metric_source() -> None:
    records = {}
    records.update(snapshot_record(date(2026, 1, 10), 25000, version=3))
    records.update(snapshot_record(date(2026, 1, 11), 5000, version=2))
    ctx = context(rows=[order_row(total=25000), order_row(total=5000)], records=records)
    result = await SaveSummaryPeriod(
        workspace_slug="shop", period_start=date(2026, 1, 10), period_end=date(2026, 1, 12)
    ).apply(ctx)
    assert result["status"] == "saved"
    assert result["period_start"] == "2026-01-10"
    assert result["period_end"] == "2026-01-12"
    assert result["timezone"] == "Asia/Jakarta"
    assert result["metric"] == METRIC_CODE
    assert result["source"] == "metric_snapshots"
    assert result["value"] == 30000
    assert result["source_version"] == 3
    assert ctx.records[("summary_period", str(TENANT))] == result


async def test_save_summary_period_rejects_incomplete_metric_source() -> None:
    records = snapshot_record(date(2026, 1, 10), 25000)
    ctx = context(rows=[order_row()], records=records)
    with pytest.raises(ValueError, match="incomplete"):
        await SaveSummaryPeriod(
            workspace_slug="shop", period_start=date(2026, 1, 10), period_end=date(2026, 1, 12)
        ).apply(ctx)
    assert ("summary_period", str(TENANT)) not in ctx.records


async def test_save_summary_period_rejects_reversed_period() -> None:
    ctx = context(rows=[order_row()])
    with pytest.raises(ValueError, match="reversed"):
        await SaveSummaryPeriod(
            workspace_slug="shop", period_start=date(2026, 1, 12), period_end=date(2026, 1, 10)
        ).apply(ctx)


# ---------------------------------------------------------------------- finance


async def test_post_expense_posts_negative_transaction_and_returns_balance() -> None:
    ctx = context(
        tables={
            "financial_accounts": [account_row()],
            "financial_transactions": [],
            "financial_transactions:sum": [(75000,)],
        },
    )
    result = await PostExpense(
        workspace_slug="shop", account_id=ACCOUNT, reference="EXP-1", amount=25000
    ).apply(ctx)
    assert result["status"] == "posted"
    assert result["account_id"] == str(ACCOUNT)
    assert result["reference"] == "EXP-1"
    assert result["amount"] == -25000
    assert result["currency"] == "IDR"
    assert result["balance_after"] == 75000
    assert len(ctx.db.added) == 1
    assert int(ctx.db.added[0].amount) == -25000
    assert str(ctx.db.added[0].account_id) == str(ACCOUNT)


async def test_post_expense_rejects_duplicate_reference_without_partial_effect() -> None:
    ctx = context(
        tables={"financial_accounts": [account_row()], "financial_transactions": [(uuid4(),)]},
    )
    with pytest.raises(ValueError, match="already posted"):
        await PostExpense(
            workspace_slug="shop", account_id=ACCOUNT, reference="EXP-1", amount=25000
        ).apply(ctx)
    assert ctx.db.added == []


async def test_post_expense_rejects_unknown_account_without_leaking() -> None:
    ctx = context(tables={"financial_accounts": []})
    with pytest.raises(ForbiddenError):
        await PostExpense(
            workspace_slug="shop", account_id=ACCOUNT, reference="EXP-1", amount=25000
        ).apply(ctx)


async def test_post_expense_requires_positive_amount() -> None:
    with pytest.raises(ValidationError):
        PostExpense(workspace_slug="shop", account_id=ACCOUNT, reference="EXP-1", amount=0)
    with pytest.raises(ValidationError):
        PostExpense(workspace_slug="shop", account_id=ACCOUNT, reference="EXP-1", amount=-5)


async def test_record_income_stores_ledger_entry_with_all_fields() -> None:
    ctx = context(
        tables={"financial_accounts": [account_row()], "financial_transactions": []},
        records={},
    )
    result = await RecordIncome(
        workspace_slug="shop",
        account_id=ACCOUNT,
        reference="INC-1",
        amount=50000,
        currency="IDR",
        effective_at=date(2026, 1, 15),
        category="sales",
    ).apply(ctx)
    assert result["status"] == "recorded"
    assert result["account_id"] == str(ACCOUNT)
    assert result["amount"] == 50000
    assert result["currency"] == "IDR"
    assert result["effective_at"] == "2026-01-15"
    assert result["category"] == "sales"
    assert int(ctx.db.added[0].amount) == 50000
    stored = await ctx.find("finance_ledger")
    assert stored == [result]


async def test_record_income_rejects_unsupported_currency() -> None:
    ctx = context(tables={"financial_accounts": [account_row()], "financial_transactions": []})
    with pytest.raises(ValueError, match="Currency"):
        await RecordIncome(
            workspace_slug="shop",
            account_id=ACCOUNT,
            reference="INC-1",
            amount=50000,
            currency="USD",
            effective_at=date(2026, 1, 15),
            category="sales",
        ).apply(ctx)
    assert ctx.db.added == []
    assert await ctx.find("finance_ledger") == []


async def test_record_income_requires_positive_amount() -> None:
    with pytest.raises(ValidationError):
        RecordIncome(
            workspace_slug="shop",
            account_id=ACCOUNT,
            reference="INC-1",
            amount=-1,
            effective_at=date(2026, 1, 15),
            category="sales",
        )


# --------------------------------------------------------------------- analytics


async def test_compare_periods_reports_change_with_period_timezone_and_source() -> None:
    rows = [
        order_row(fulfilled_at=datetime(2026, 1, 2, 12, 0, tzinfo=UTC), total=10000),
        order_row(fulfilled_at=datetime(2026, 1, 9, 12, 0, tzinfo=UTC), total=20000),
    ]
    ctx = context(rows=rows)
    result = await ComparePeriods(
        workspace_slug="shop",
        baseline_start=date(2026, 1, 1),
        baseline_end=date(2026, 1, 8),
        current_start=date(2026, 1, 8),
        current_end=date(2026, 1, 15),
    ).apply(ctx)
    assert result["status"] == "compared"
    assert result["metric"] == METRIC_CODE
    assert result["timezone"] == "Asia/Jakarta"
    assert result["baseline"]["value"] == 10000
    assert result["current"]["value"] == 20000
    assert result["change"] == 10000
    assert result["baseline"]["source"] == "orders"
    stored = await ctx.find("period_comparisons")
    assert stored == [result]


async def test_compare_periods_rejects_unequal_periods() -> None:
    ctx = context(rows=[order_row()])
    with pytest.raises(ValueError, match="not comparable"):
        await ComparePeriods(
            workspace_slug="shop",
            baseline_start=date(2026, 1, 1),
            baseline_end=date(2026, 1, 8),
            current_start=date(2026, 1, 8),
            current_end=date(2026, 1, 16),
        ).apply(ctx)
    assert await ctx.find("period_comparisons") == []


# ----------------------------------------------------------------- digital twin


async def test_freeze_business_snapshot_records_metric_version_and_cutoff() -> None:
    day = date(2026, 1, 10)
    records = snapshot_record(day, 25000, version=4)
    ctx = context(
        rows=[order_row(total=25000)],
        tables={"financial_transactions:sum": [(100000,)], "stock_balances": [(PRODUCT, 7, 1)]},
        records=records,
    )
    result = await FreezeBusinessSnapshot(workspace_slug="shop", day=day).apply(ctx)
    assert result["status"] == "frozen"
    assert result["day"] == "2026-01-10"
    assert result["cut_off"] == NOW.isoformat()
    assert result["metrics"][0]["metric_id"] == str(metric_snapshot_id(TENANT, day))
    assert result["metrics"][0]["source_version"] == 4
    assert result["metrics"][0]["period_start"] == "2026-01-10"
    assert result["metrics"][0]["period_end"] == "2026-01-11"
    assert result["cash_position"] == 100000
    assert result["stock"] == [{"product_id": str(PRODUCT), "quantity": 7, "reserved": 1}]
    assert result["version"] == 1
    stored = await ctx.find("business_snapshots")
    assert stored == [result]


async def test_freeze_business_snapshot_rejects_metric_from_different_period() -> None:
    day = date(2026, 1, 10)
    records = snapshot_record(day, 25000, period_end=date(2026, 1, 17))
    ctx = context(rows=[order_row(total=25000)], records=records)
    with pytest.raises(ValueError, match="different period"):
        await FreezeBusinessSnapshot(workspace_slug="shop", day=day).apply(ctx)
    assert await ctx.find("business_snapshots") == []


async def test_freeze_business_snapshot_requires_existing_metric() -> None:
    ctx = context(rows=[order_row(total=25000)])
    with pytest.raises(ValueError, match="missing"):
        await FreezeBusinessSnapshot(workspace_slug="shop", day=date(2026, 1, 10)).apply(ctx)


async def test_freeze_business_snapshot_rejects_stale_metric_value() -> None:
    day = date(2026, 1, 10)
    records = snapshot_record(day, 999000)
    ctx = context(rows=[order_row(total=25000)], records=records)
    with pytest.raises(ValueError, match="stale"):
        await FreezeBusinessSnapshot(workspace_slug="shop", day=day).apply(ctx)
    assert await ctx.find("business_snapshots") == []


async def test_compare_snapshots_reports_deltas_with_source_versions() -> None:
    base_id, cur_id = uuid4(), uuid4()

    def metrics(value: int, version: int):
        return [
            {
                "metric": METRIC_CODE,
                "metric_id": str(metric_snapshot_id(TENANT, date(2026, 1, 10))),
                "value": value,
                "source_version": version,
                "period_start": "2026-01-10",
                "period_end": "2026-01-11",
            }
        ]

    records = {
        ("business_snapshots", str(base_id)): {
            "snapshot_id": str(base_id),
            "day": "2026-01-10",
            "cut_off": "2026-01-10T12:00:00+00:00",
            "metrics": metrics(25000, 3),
        },
        ("business_snapshots", str(cur_id)): {
            "snapshot_id": str(cur_id),
            "day": "2026-01-11",
            "cut_off": "2026-01-11T12:00:00+00:00",
            "metrics": metrics(30000, 5),
        },
    }
    ctx = context(records=records)
    result = await CompareSnapshots(
        workspace_slug="shop", baseline_id=base_id, current_id=cur_id
    ).apply(ctx)
    assert result["status"] == "compared"
    assert result["baseline"]["snapshot_id"] == str(base_id)
    assert result["current"]["snapshot_id"] == str(cur_id)
    delta = result["deltas"][0]
    assert delta["metric"] == METRIC_CODE
    assert delta["baseline_value"] == 25000
    assert delta["current_value"] == 30000
    assert delta["delta"] == 5000
    assert delta["baseline_source_version"] == 3
    assert delta["current_source_version"] == 5
    assert delta["baseline_cut_off"] == "2026-01-10T12:00:00+00:00"
    assert delta["current_cut_off"] == "2026-01-11T12:00:00+00:00"
    assert (await ctx.find("snapshot_comparisons")) == [result]


async def test_compare_snapshots_rejects_different_metric_definitions() -> None:
    base_id, cur_id = uuid4(), uuid4()
    records = {
        ("business_snapshots", str(base_id)): {
            "snapshot_id": str(base_id),
            "day": "2026-01-10",
            "cut_off": "2026-01-10T12:00:00+00:00",
            "metrics": [{"metric": METRIC_CODE, "value": 1, "source_version": 1}],
        },
        ("business_snapshots", str(cur_id)): {
            "snapshot_id": str(cur_id),
            "day": "2026-01-11",
            "cut_off": "2026-01-11T12:00:00+00:00",
            "metrics": [{"metric": "other_metric", "value": 1, "source_version": 1}],
        },
    }
    ctx = context(records=records)
    with pytest.raises(ValueError, match="Metric definitions"):
        await CompareSnapshots(workspace_slug="shop", baseline_id=base_id, current_id=cur_id).apply(
            ctx
        )


async def test_compare_snapshots_rejects_cross_tenant_or_missing_snapshot() -> None:
    ctx = context(records={})
    with pytest.raises(ForbiddenError):
        await CompareSnapshots(
            workspace_slug="shop", baseline_id=uuid4(), current_id=uuid4()
        ).apply(ctx)


# --------------------------------------------------------------------- sandbox


async def test_simulate_price_change_projects_margin_without_touching_active_price() -> None:
    records = product_records(price=18000, version=2)
    ctx = context(tables={"purchase_order_items": [(12000,)]}, records=records)
    result = await SimulatePriceChange(workspace_slug="shop", product_id=PRODUCT).apply(ctx)
    assert result["status"] == "simulated"
    assert result["product_id"] == str(PRODUCT)
    assert result["assumptions"]["price_change_percent"] == 10
    assert result["assumptions"]["base_cost"] == 12000
    assert result["assumptions"]["current_price"] == 18000
    assert result["baseline"] == {"price": 18000, "cost": 12000, "margin": 6000}
    assert result["projected"]["price"] == 19800
    assert result["projected"]["margin"] == 7800
    assert result["margin_delta"] == 1800
    assert ctx.db.added == []
    assert (await ctx.find("simulation_scenarios")) == [result]


async def test_simulate_price_change_rejects_unknown_base_cost() -> None:
    ctx = context(tables={"purchase_order_items": []}, records=product_records())
    with pytest.raises(ValueError, match="Base cost"):
        await SimulatePriceChange(workspace_slug="shop", product_id=PRODUCT).apply(ctx)
    assert await ctx.find("simulation_scenarios") == []


async def test_simulate_price_change_rejects_inactive_price() -> None:
    ctx = context(
        tables={"purchase_order_items": [(12000,)]}, records=product_records(active=False)
    )
    with pytest.raises(ValueError, match="active price"):
        await SimulatePriceChange(workspace_slug="shop", product_id=PRODUCT).apply(ctx)


def scenario_record(price=18000, cost=12000, pct=10) -> dict[str, Any]:
    scenario_id = uuid4()
    record = {
        "scenario_id": str(scenario_id),
        "product_id": str(PRODUCT),
        "status": "simulated",
        "assumptions": {"price_change_percent": pct, "base_cost": cost, "current_price": price},
        "baseline": {"price": price, "cost": cost, "margin": price - cost},
        "projected": {
            "price": price * (100 + pct) // 100,
            "margin": price * (100 + pct) // 100 - cost,
        },
        "margin_delta": price * pct // 100,
        "created_at": "2026-01-15T12:00:00+00:00",
    }
    return scenario_id, record


async def test_compare_scenarios_lists_projections_side_by_side() -> None:
    id_a, rec_a = scenario_record(price=18000, cost=12000, pct=10)
    id_b, rec_b = scenario_record(price=18000, cost=12000, pct=20)
    records = {
        ("simulation_scenarios", str(id_a)): rec_a,
        ("simulation_scenarios", str(id_b)): rec_b,
    }
    records.update(product_records(price=18000))
    ctx = context(tables={"purchase_order_items": [(12000,)]}, records=records)
    result = await CompareScenarios(workspace_slug="shop", scenario_ids=[id_a, id_b]).apply(ctx)
    assert result["status"] == "compared"
    assert [s["scenario_id"] for s in result["scenarios"]] == [str(id_a), str(id_b)]
    assert result["scenarios"][0]["assumptions"]["price_change_percent"] == 10
    assert result["scenarios"][1]["assumptions"]["price_change_percent"] == 20
    assert ctx.db.added == []
    assert len(await ctx.find("scenario_comparisons")) == 1


async def test_compare_scenarios_rejects_stale_baseline() -> None:
    id_a, rec_a = scenario_record(price=15000, cost=12000)
    records = {("simulation_scenarios", str(id_a)): rec_a}
    records.update(product_records(price=18000))
    ctx = context(tables={"purchase_order_items": [(12000,)]}, records=records)
    with pytest.raises(ValueError, match="stale"):
        await CompareScenarios(workspace_slug="shop", scenario_ids=[id_a, uuid4()]).apply(ctx)


async def test_compare_scenarios_rejects_incomplete_assumptions() -> None:
    id_a, rec_a = scenario_record()
    del rec_a["baseline"]["cost"]
    id_b, rec_b = scenario_record()
    records = {
        ("simulation_scenarios", str(id_a)): rec_a,
        ("simulation_scenarios", str(id_b)): rec_b,
    }
    records.update(product_records())
    ctx = context(tables={"purchase_order_items": [(12000,)]}, records=records)
    with pytest.raises(ValueError, match="incomplete"):
        await CompareScenarios(workspace_slug="shop", scenario_ids=[id_a, id_b]).apply(ctx)


# --------------------------------------------------------------------- outcome


def outcome_record(
    status="completed", end="2026-01-15T00:00:00+00:00"
) -> tuple[UUID, dict[str, Any]]:
    outcome_id = uuid4()
    record = {
        "outcome_id": str(outcome_id),
        "execution_id": str(uuid4()),
        "proposal_id": str(uuid4()),
        "metric_id": str(metric_snapshot_id(TENANT, date(2026, 1, 10))),
        "start": "2026-01-10T00:00:00+00:00",
        "end": end,
        "target": 20000,
        "delta": 5000,
        "observed_at": "2026-01-15T00:00:00+00:00",
        "source_version": 3,
        "status": status,
    }
    return outcome_id, record


async def test_record_outcome_feedback_links_window_outcome_and_action() -> None:
    outcome_id, record = outcome_record()
    ctx = context(records={("outcome", str(outcome_id)): record})
    result = await RecordOutcomeFeedback(
        workspace_slug="shop", outcome_id=outcome_id, feedback="Price cut worked"
    ).apply(ctx)
    assert result["status"] == "recorded"
    assert result["outcome_id"] == str(outcome_id)
    assert result["execution_id"] == record["execution_id"]
    assert result["proposal_id"] == record["proposal_id"]
    assert result["window"] == {"start": record["start"], "end": record["end"]}
    assert result["feedback"] == "Price cut worked"
    assert (await ctx.find("outcome_feedback")) == [result]


async def test_record_outcome_feedback_rejects_open_measurement_window() -> None:
    outcome_id, record = outcome_record(end="2026-01-20T00:00:00+00:00")
    ctx = context(records={("outcome", str(outcome_id)): record})
    with pytest.raises(ValueError, match="window"):
        await RecordOutcomeFeedback(
            workspace_slug="shop", outcome_id=outcome_id, feedback="x"
        ).apply(ctx)
    assert await ctx.find("outcome_feedback") == []


async def test_record_outcome_feedback_rejects_unverified_outcome() -> None:
    outcome_id, record = outcome_record(status="pending")
    ctx = context(records={("outcome", str(outcome_id)): record})
    with pytest.raises(ValueError, match="verified"):
        await RecordOutcomeFeedback(
            workspace_slug="shop", outcome_id=outcome_id, feedback="x"
        ).apply(ctx)


# -------------------------------------------------------------------- overview


async def test_read_insights_returns_named_lists_and_setup_state() -> None:
    day = date(2026, 1, 10)
    records = snapshot_record(day, 25000, version=1)
    tables = {
        "financial_accounts": [(ACCOUNT, "CASH", "Cash drawer", 75000)],
        "financial_transactions": [(uuid4(), ACCOUNT, "EXP-1", -25000, NOW)],
        "orders": [
            SimpleNamespace(
                id=uuid4(),
                reference="ORD-1",
                status="fulfilled",
                fulfilled_at=NOW,
                created_at=NOW,
                total_amount=25000,
            )
        ],
        "products": [(PRODUCT, "COF", "Coffee")],
        "product_prices": [(18000, NOW)],
        "stock_balances": [(PRODUCT, 7, 1)],
    }
    ctx = context(tables=tables, records=records)
    data = await read_insights(ctx, "shop")
    assert data["workspace"]["slug"] == "shop"
    assert data["workspace"]["tenant_id"] == str(TENANT)
    assert data["workspace"]["timezone"] == "Asia/Jakarta"
    assert data["setup"]["required"] is False
    assert data["setup"]["missing"] == []
    assert data["accounts"] == [
        {"id": str(ACCOUNT), "code": "CASH", "name": "Cash drawer", "balance": 75000}
    ]
    assert data["transactions"][0]["reference"] == "EXP-1"
    assert data["transactions"][0]["amount"] == -25000
    assert data["orders"][0]["reference"] == "ORD-1"
    assert data["products"][0]["sku"] == "COF"
    assert data["products"][0]["price"] == 18000
    assert data["metrics"] and data["metrics"][0]["value"] == 25000
    for key in ("snapshots", "scenarios", "outcomes", "feedback", "cards"):
        assert key in data
    assert data["summary_period"] is None


async def test_read_insights_flags_first_use_setup_when_business_data_incomplete() -> None:
    ctx = context(settings=None, tables={})
    data = await read_insights(ctx, "shop")
    assert data["setup"]["required"] is True
    assert "configure_timezone" in data["setup"]["missing"]
    assert "create_financial_account" in data["setup"]["missing"]
    assert "register_product" in data["setup"]["missing"]
    assert data["accounts"] == []
    assert data["transactions"] == []


# ---------------------------------------------------------------------- router


def test_insights_router_exposes_exact_registry_paths() -> None:
    from oxii.api.insights_router import router

    routes = {(route.path, frozenset(route.methods)) for route in router.routes}
    expected = {
        ("/command-center/requests", frozenset({"POST"})),
        ("/command-center/period", frozenset({"POST"})),
        ("/finance/requests", frozenset({"POST"})),
        ("/finance/income", frozenset({"POST"})),
        ("/analytics/requests", frozenset({"POST"})),
        ("/analytics/period-comparison", frozenset({"POST"})),
        ("/digital-twin/requests", frozenset({"POST"})),
        ("/digital-twin/snapshots/compare", frozenset({"POST"})),
        ("/sandbox/requests", frozenset({"POST"})),
        ("/sandbox/scenarios/compare", frozenset({"POST"})),
        ("/outcome/requests", frozenset({"POST"})),
        ("/outcomes/feedback", frozenset({"POST"})),
        ("/insights", frozenset({"GET"})),
    }
    assert expected <= routes
