from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import pytest

from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity
from oxii.modules.growth.campaigns import ApproveCampaign, DraftCampaign
from oxii.modules.growth.customers import UpdateCustomerContact
from oxii.modules.growth.inbox import LinkConversation
from oxii.modules.growth.market import CompareMarketObservations, RecordMarketObservation
from oxii.modules.growth.strategy import PlanStrategy, ReviewStrategyProgress

TENANT = uuid4()
OTHER_TENANT = uuid4()
OWNER = Identity(uuid4(), TENANT, "owner@example.test", "owner", "session", uuid4())
USER = Identity(uuid4(), TENANT, "user@example.test", "USER", "session", uuid4())
VIEWER = Identity(uuid4(), TENANT, "viewer@example.test", "viewer", "session", uuid4())
OUTSIDER = Identity(uuid4(), OTHER_TENANT, "outsider@example.test", "owner", "session", uuid4())
NOW = datetime.now(UTC)
FUTURE = NOW + timedelta(days=30)
PAST = NOW - timedelta(days=1)


class FakeContext:
    def __init__(
        self, actor: Identity, store: dict[tuple[str, str], dict[str, Any]] | None = None
    ) -> None:
        self.db = None
        self.actor = actor
        self.now = NOW
        self.store = store if store is not None else {}

    def require(self, *roles: str) -> None:
        if self.actor.role not in roles:
            raise ForbiddenError("Role not allowed")

    async def lookup(self, kind: str, key: Any) -> dict[str, Any] | None:
        record = self.store.get((kind, str(key)))
        if record is None or record.get("tenant_id") not in (None, str(self.actor.tenant_id)):
            return None
        return dict(record)

    async def get(self, kind: str, key: Any) -> dict[str, Any]:
        record = await self.lookup(kind, key)
        if record is None:
            raise ForbiddenError("Record not found in tenant")
        return record

    async def find(self, kind: str, **filters: str) -> list[dict[str, Any]]:
        found = []
        for (store_kind, _key), record in self.store.items():
            if store_kind != kind:
                continue
            if record.get("tenant_id") not in (None, str(self.actor.tenant_id)):
                continue
            if all(str(record.get(field)) == str(value) for field, value in filters.items()):
                found.append(dict(record))
        return found

    async def put(self, kind: str, key: Any, value: dict[str, Any]) -> None:
        self.store[(kind, str(key))] = {"tenant_id": str(self.actor.tenant_id), **value}


def plan_cmd(**overrides: Any) -> PlanStrategy:
    params: dict[str, Any] = {
        "workspace_slug": "shop",
        "baseline_margin": 20.0,
        "target_margin": 35.0,
        "deadline": FUTURE,
    }
    params.update(overrides)
    return PlanStrategy(**params)


async def test_plan_strategy_records_margin_delta() -> None:
    ctx = FakeContext(OWNER)
    result = await plan_cmd().apply(ctx)
    assert result["status"] == "planned"
    assert result["version"] == 1
    assert result["margin_delta"] == pytest.approx(15.0)
    stored = ctx.store[("strategy_plan", result["plan_id"])]
    assert stored["baseline_margin"] == 20.0
    assert stored["target_margin"] == 35.0
    assert stored["deadline"] == FUTURE.isoformat()


async def test_plan_strategy_rejects_past_deadline_without_partial_effect() -> None:
    ctx = FakeContext(OWNER)
    with pytest.raises(ValueError, match="Deadline"):
        await plan_cmd(deadline=PAST).apply(ctx)
    assert not any(kind == "strategy_plan" for kind, _ in ctx.store)


async def test_commands_require_owner_or_user_role() -> None:
    ctx = FakeContext(VIEWER)
    with pytest.raises(ForbiddenError):
        await plan_cmd().apply(ctx)
    with pytest.raises(ForbiddenError):
        await RecordMarketObservation(
            workspace_slug="shop", product="Kopi", competitor="A", price=10, source="web"
        ).apply(ctx)
    store = FakeContext(OWNER).store
    customer_id = str(uuid4())
    store[("customer", customer_id)] = {
        "tenant_id": str(TENANT),
        "customer_id": customer_id,
        "code": "C-1",
        "status": "active",
        "version": 1,
    }
    outsider = FakeContext(OUTSIDER, store)
    with pytest.raises(ForbiddenError):
        await UpdateCustomerContact(
            workspace_slug="shop",
            customer_id=customer_id,
            consent=True,
            expected_version=0,
            phone="081234",
        ).apply(outsider)


async def test_review_strategy_progress_computes_from_baseline_target_period() -> None:
    ctx = FakeContext(OWNER)
    plan = await plan_cmd().apply(ctx)
    result = await ReviewStrategyProgress(
        workspace_slug="shop",
        strategy_id=UUID(plan["plan_id"]),
        expected_version=1,
        observed_margin=27.5,
        period_start=NOW - timedelta(days=7),
        period_end=NOW,
    ).apply(ctx)
    assert result["status"] == "reviewed"
    assert result["version"] == 2
    assert result["progress"] == pytest.approx(0.5)
    plan_after = ctx.store[("strategy_plan", plan["plan_id"])]
    assert plan_after["version"] == 2
    review = ctx.store[("strategy_review", result["review_id"])]
    assert review["strategy_id"] == plan["plan_id"]
    assert review["baseline_margin"] == 20.0


async def test_review_strategy_rejects_missing_period_or_stale_version() -> None:
    ctx = FakeContext(OWNER)
    plan = await plan_cmd().apply(ctx)
    strategy_id = UUID(plan["plan_id"])
    with pytest.raises(ValueError, match="period"):
        await ReviewStrategyProgress(
            workspace_slug="shop",
            strategy_id=strategy_id,
            expected_version=1,
            observed_margin=30.0,
        ).apply(ctx)
    with pytest.raises(ValueError, match="period"):
        await ReviewStrategyProgress(
            workspace_slug="shop",
            strategy_id=strategy_id,
            expected_version=1,
            observed_margin=30.0,
            period_start=NOW,
            period_end=NOW - timedelta(days=1),
        ).apply(ctx)
    with pytest.raises(ValueError, match="changed"):
        await ReviewStrategyProgress(
            workspace_slug="shop",
            strategy_id=strategy_id,
            expected_version=7,
            observed_margin=30.0,
            period_start=NOW - timedelta(days=7),
            period_end=NOW,
        ).apply(ctx)
    assert not any(kind == "strategy_review" for kind, _ in ctx.store)


async def test_record_market_observation_requires_source() -> None:
    ctx = FakeContext(OWNER)
    with pytest.raises(ValueError, match="source"):
        await RecordMarketObservation(
            workspace_slug="shop", product="Kopi", competitor="A", price=15000, source="  "
        ).apply(ctx)
    assert not any(kind == "market_observation" for kind, _ in ctx.store)
    result = await RecordMarketObservation(
        workspace_slug="shop", product="Kopi", competitor="A", price=15000, source="web shop A"
    ).apply(ctx)
    assert result["status"] == "recorded"
    assert result["source"] == "web shop A"
    assert result["observed_at"] == NOW.isoformat()
    stored = ctx.store[("market_observation", result["observation_id"])]
    assert stored["price"] == 15000
    assert stored["product"] == "Kopi"


async def test_compare_market_observations_lists_product_price_source_time() -> None:
    ctx = FakeContext(OWNER)
    first = await RecordMarketObservation(
        workspace_slug="shop", product="Kopi", competitor="A", price=15000, source="web"
    ).apply(ctx)
    second = await RecordMarketObservation(
        workspace_slug="shop", product="Kopi", competitor="B", price=18000, source="survey"
    ).apply(ctx)
    result = await CompareMarketObservations(
        workspace_slug="shop", observation_ids=[second["observation_id"], first["observation_id"]]
    ).apply(ctx)
    assert result["status"] == "compared"
    assert result["price_spread"] == 3000
    assert [item["price"] for item in result["items"]] == [15000, 18000]
    for item in result["items"]:
        assert {"product", "price", "source", "observed_at"} <= set(item)


async def test_compare_rejects_unverifiable_observation() -> None:
    ctx = FakeContext(OWNER)
    first = await RecordMarketObservation(
        workspace_slug="shop", product="Kopi", competitor="A", price=15000, source="web"
    ).apply(ctx)
    with pytest.raises(ValueError, match="verif"):
        await CompareMarketObservations(
            workspace_slug="shop", observation_ids=[first["observation_id"], str(uuid4())]
        ).apply(ctx)
    ctx.store[("market_observation", str(uuid4()))] = {
        "tenant_id": str(TENANT),
        "observation_id": "x",
        "product": "Kopi",
        "price": 1,
    }
    ids = [
        first["observation_id"],
        next(
            k[1]
            for k in ctx.store
            if k[0] == "market_observation" and k[1] != first["observation_id"]
        ),
    ]
    with pytest.raises(ValueError, match="verif"):
        await CompareMarketObservations(workspace_slug="shop", observation_ids=ids).apply(ctx)


async def test_draft_campaign_within_budget_returns_draft_without_sending() -> None:
    ctx = FakeContext(OWNER)
    result = await DraftCampaign(
        workspace_slug="shop",
        name="Promo Kopi",
        objective="penjualan",
        target_audience="pelajar",
        budget_cap=100000,
        cost=80000,
    ).apply(ctx)
    assert result["status"] == "draft"
    assert result["sent"] is False
    assert result["remaining"] == 20000
    assert result["target_audience"] == "pelajar"
    stored = ctx.store[("campaign", result["campaign_id"])]
    assert stored["status"] == "draft"
    assert stored["version"] == 1


async def test_draft_campaign_rejects_cost_over_cap() -> None:
    ctx = FakeContext(OWNER)
    with pytest.raises(ValueError, match="budget"):
        await DraftCampaign(
            workspace_slug="shop",
            name="Promo",
            objective="penjualan",
            target_audience="semua",
            budget_cap=100000,
            cost=120000,
        ).apply(ctx)
    assert not any(kind == "campaign" for kind, _ in ctx.store)


async def test_approve_campaign_requires_review_and_budget_check() -> None:
    ctx = FakeContext(OWNER)
    draft = await DraftCampaign(
        workspace_slug="shop",
        name="Promo",
        objective="penjualan",
        target_audience="semua",
        budget_cap=100000,
        cost=80000,
    ).apply(ctx)
    campaign_id = draft["campaign_id"]
    with pytest.raises(ValueError, match="review"):
        await ApproveCampaign(
            workspace_slug="shop",
            campaign_id=campaign_id,
            expected_version=1,
            content_reviewed=False,
        ).apply(ctx)
    with pytest.raises(ValueError, match="changed"):
        await ApproveCampaign(
            workspace_slug="shop",
            campaign_id=campaign_id,
            expected_version=9,
            content_reviewed=True,
        ).apply(ctx)
    result = await ApproveCampaign(
        workspace_slug="shop", campaign_id=campaign_id, expected_version=1, content_reviewed=True
    ).apply(ctx)
    assert result["status"] == "approved"
    assert result["scheduled"] is True
    assert result["version"] == 2
    stored = ctx.store[("campaign", campaign_id)]
    assert stored["status"] == "approved"
    assert stored["scheduled_at"] == NOW.isoformat()
    with pytest.raises(ValueError, match="draft"):
        await ApproveCampaign(
            workspace_slug="shop",
            campaign_id=campaign_id,
            expected_version=2,
            content_reviewed=True,
        ).apply(ctx)


async def _register(ctx: FakeContext, code: str, phone: str | None = None) -> str:
    customer_id = str(uuid4())
    await ctx.put(
        "customer",
        UUID(customer_id),
        {
            "customer_id": customer_id,
            "code": code,
            "name": f"Customer {code}",
            "status": "active",
            "version": 1,
            "created_at": NOW.isoformat(),
        },
    )
    if phone is not None:
        await ctx.put(
            "customer_contact",
            UUID(customer_id),
            {
                "customer_id": customer_id,
                "code": code,
                "phone": phone,
                "email": None,
                "contact_name": None,
                "version": 1,
                "updated_at": NOW.isoformat(),
            },
        )
    return customer_id


async def test_link_conversation_by_unique_number() -> None:
    ctx = FakeContext(OWNER)
    customer_id = await _register(ctx, "C-1", phone="081234")
    result = await LinkConversation(
        workspace_slug="shop", channel="whatsapp", counterparty_number="081234"
    ).apply(ctx)
    assert result["status"] == "linked"
    assert result["customer_id"] == customer_id
    stored = ctx.store[("conversation", result["conversation_id"])]
    assert stored["customer_id"] == customer_id
    assert stored["status"] == "linked"
    assert stored["owner_id"] == str(OWNER.user_id)


async def test_link_conversation_rejects_ambiguous_or_unknown_number() -> None:
    ctx = FakeContext(OWNER)
    first = await _register(ctx, "C-1", phone="081234")
    await _register(ctx, "C-2", phone="081234")
    with pytest.raises(ValueError, match="multiple"):
        await LinkConversation(
            workspace_slug="shop", channel="whatsapp", counterparty_number="081234"
        ).apply(ctx)
    with pytest.raises(ValueError, match="No customer"):
        await LinkConversation(
            workspace_slug="shop", channel="whatsapp", counterparty_number="089999"
        ).apply(ctx)
    assert not any(kind == "conversation" for kind, _ in ctx.store)
    explicit = await LinkConversation(
        workspace_slug="shop",
        channel="whatsapp",
        counterparty_number="081234",
        customer_id=first,
    ).apply(ctx)
    assert explicit["customer_id"] == first
    with pytest.raises(ForbiddenError):
        await LinkConversation(
            workspace_slug="shop",
            channel="whatsapp",
            counterparty_number="081234",
            customer_id=str(uuid4()),
        ).apply(ctx)
    assert sum(1 for kind, _ in ctx.store if kind == "conversation") == 1


async def test_update_customer_contact_requires_consent_and_audits_previous() -> None:
    ctx = FakeContext(OWNER)
    customer_id = await _register(ctx, "C-1", phone="081234")
    with pytest.raises(ForbiddenError, match="consent"):
        await UpdateCustomerContact(
            workspace_slug="shop",
            customer_id=customer_id,
            consent=False,
            expected_version=1,
            phone="085678",
        ).apply(ctx)
    result = await UpdateCustomerContact(
        workspace_slug="shop",
        customer_id=customer_id,
        consent=True,
        expected_version=1,
        phone="085678",
        email="buyer@example.test",
    ).apply(ctx)
    assert result["status"] == "updated"
    assert result["version"] == 2
    assert result["contact"]["phone"] == "085678"
    assert result["previous"]["phone"] == "081234"
    stored = ctx.store[("customer_contact", customer_id)]
    assert stored["version"] == 2
    assert stored["previous"]["phone"] == "081234"
    with pytest.raises(ValueError, match="changed"):
        await UpdateCustomerContact(
            workspace_slug="shop",
            customer_id=customer_id,
            consent=True,
            expected_version=1,
            phone="081111",
        ).apply(ctx)


async def test_update_customer_contact_rejects_duplicate_or_invalid_contact() -> None:
    ctx = FakeContext(OWNER)
    first = await _register(ctx, "C-1", phone="081234")
    second = await _register(ctx, "C-2", phone="085555")
    with pytest.raises(ValueError, match="another customer"):
        await UpdateCustomerContact(
            workspace_slug="shop",
            customer_id=second,
            consent=True,
            expected_version=1,
            phone="081234",
        ).apply(ctx)
    with pytest.raises(ValueError, match="valid"):
        await UpdateCustomerContact(
            workspace_slug="shop",
            customer_id=first,
            consent=True,
            expected_version=1,
            email="not-an-email",
        ).apply(ctx)
    with pytest.raises(ValueError, match="required"):
        await UpdateCustomerContact(
            workspace_slug="shop",
            customer_id=first,
            consent=True,
            expected_version=1,
        ).apply(ctx)
    stored = ctx.store[("customer_contact", first)]
    assert stored["version"] == 1


async def test_user_role_is_accepted_for_growth_commands() -> None:
    ctx = FakeContext(USER)
    result = await plan_cmd().apply(ctx)
    assert result["status"] == "planned"
