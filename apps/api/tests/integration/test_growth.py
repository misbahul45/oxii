from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from main import create_app
from oxii.api.growth_router import router as growth_router
from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.core.dependencies import get_session_factory
from oxii.core.errors import ForbiddenError, IdempotencyConflictError
from oxii.core.security import Identity, create_session_token
from oxii.modules.foundation.models import Customer, Order
from oxii.modules.growth import (
    ApproveCampaign,
    CompareMarketObservations,
    DraftCampaign,
    LinkConversation,
    PlanStrategy,
    RecordMarketObservation,
    RegisterCustomer,
    ReviewStrategyProgress,
    UpdateCustomerContact,
    growth_data,
)
from oxii.modules.workspace.operations import open_context
from tests.integration.workspace_case import Shop

pytestmark = pytest.mark.integration


def _token(identity: Identity) -> str:
    return create_session_token(
        user_id=identity.user_id,
        tenant_id=identity.tenant_id,
        email=identity.email,
        role=identity.role,
        session_id=identity.session_id,
        secret=get_settings().session_secret_value,
        ttl_seconds=300,
    )


async def test_growth_commands_service_level_with_verified_user() -> None:
    engine = create_engine(get_settings())
    try:
        async with engine.connect() as connection, connection.begin():
            factory = async_sessionmaker(
                connection, expire_on_commit=False, join_transaction_mode="create_savepoint"
            )
            async with AsyncSession(connection, join_transaction_mode="create_savepoint") as db:
                shop = Shop(db)
                await db.flush()
                user = await shop.provision_user()
                slug = shop.tenant.slug
                assert factory is not None

                ctx = await open_context(db, user, slug)
                first_use = await growth_data(ctx, slug)
                for name in (
                    "customers",
                    "conversations",
                    "leads",
                    "strategies",
                    "observations",
                    "campaigns",
                ):
                    assert first_use[name] == []

                key = str(uuid4())
                customer = await shop.run(
                    "USER", RegisterCustomer, key=key, name="Budi", code="C-1"
                )
                assert customer["status"] == "active"
                assert customer["code"] == "C-1"
                replay = await shop.run("USER", RegisterCustomer, key=key, name="Budi", code="C-1")
                assert replay == customer
                with pytest.raises(IdempotencyConflictError):
                    await shop.run("USER", RegisterCustomer, key=key, name="Budi", code="C-2")
                with pytest.raises(ValueError, match="already in use"):
                    await shop.run("USER", RegisterCustomer, name="Budi Lagi", code="C-1")

                row = await db.scalar(
                    select(Customer).where(
                        Customer.tenant_id == shop.tenant.id, Customer.code == "C-1"
                    )
                )
                assert row is not None
                assert str(row.id) == customer["customer_id"]
                order = Order(
                    tenant_id=shop.tenant.id,
                    customer_id=row.id,
                    reference=f"ORD-{uuid4().hex[:8]}",
                    status="draft",
                )
                db.add(order)
                await db.flush()

                contact = await shop.run(
                    "USER",
                    UpdateCustomerContact,
                    customer_id=customer["customer_id"],
                    consent=True,
                    expected_version=0,
                    phone="081234567",
                    email="budi@example.test",
                )
                assert contact["status"] == "updated"
                assert contact["version"] == 1
                with pytest.raises(ForbiddenError):
                    await shop.run(
                        "USER",
                        UpdateCustomerContact,
                        customer_id=customer["customer_id"],
                        consent=False,
                        expected_version=1,
                        phone="089999",
                    )

                conversation = await shop.run(
                    "USER",
                    LinkConversation,
                    channel="whatsapp",
                    counterparty_number="081234567",
                )
                assert conversation["status"] == "linked"
                assert conversation["customer_id"] == customer["customer_id"]
                with pytest.raises(ValueError, match="No customer"):
                    await shop.run(
                        "USER",
                        LinkConversation,
                        channel="whatsapp",
                        counterparty_number="080000",
                    )

                deadline = datetime.now(UTC) + timedelta(days=10)
                plan = await shop.run(
                    "USER",
                    PlanStrategy,
                    baseline_margin=20.0,
                    target_margin=30.0,
                    deadline=deadline,
                )
                assert plan["status"] == "planned"
                assert plan["margin_delta"] == pytest.approx(10.0)
                with pytest.raises(ValueError, match="Deadline"):
                    await shop.run(
                        "USER",
                        PlanStrategy,
                        baseline_margin=20.0,
                        target_margin=30.0,
                        deadline=datetime.now(UTC) - timedelta(days=1),
                    )
                review = await shop.run(
                    "USER",
                    ReviewStrategyProgress,
                    strategy_id=plan["plan_id"],
                    expected_version=1,
                    observed_margin=25.0,
                    period_start=datetime.now(UTC) - timedelta(days=7),
                    period_end=datetime.now(UTC),
                )
                assert review["status"] == "reviewed"
                assert review["progress"] == pytest.approx(0.5)

                first_obs = await shop.run(
                    "USER",
                    RecordMarketObservation,
                    product="Kopi",
                    competitor="A",
                    price=15000,
                    source="web",
                )
                second_obs = await shop.run(
                    "USER",
                    RecordMarketObservation,
                    product="Kopi",
                    competitor="B",
                    price=18000,
                    source="survey",
                )
                with pytest.raises(ValueError, match="source"):
                    await shop.run(
                        "USER",
                        RecordMarketObservation,
                        product="Kopi",
                        competitor="C",
                        price=1,
                        source="   ",
                    )
                comparison = await shop.run(
                    "USER",
                    CompareMarketObservations,
                    observation_ids=[first_obs["observation_id"], second_obs["observation_id"]],
                )
                assert comparison["status"] == "compared"
                assert comparison["price_spread"] == 3000

                campaign = await shop.run(
                    "USER",
                    DraftCampaign,
                    name="Promo Kopi",
                    objective="penjualan",
                    target_audience="pelajar",
                    budget_cap=100000,
                    cost=80000,
                )
                assert campaign["status"] == "draft"
                assert campaign["sent"] is False
                with pytest.raises(ValueError, match="budget"):
                    await shop.run(
                        "USER",
                        DraftCampaign,
                        name="Terlalu mahal",
                        objective="penjualan",
                        target_audience="semua",
                        budget_cap=100000,
                        cost=200000,
                    )
                approved = await shop.run(
                    "USER",
                    ApproveCampaign,
                    campaign_id=campaign["campaign_id"],
                    expected_version=1,
                    content_reviewed=True,
                )
                assert approved["status"] == "approved"
                assert approved["scheduled"] is True
                unreviewed = await shop.run(
                    "USER",
                    DraftCampaign,
                    name="Belum direview",
                    objective="penjualan",
                    target_audience="semua",
                    budget_cap=100,
                    cost=10,
                )
                with pytest.raises(ValueError, match="review"):
                    await shop.run(
                        "USER",
                        ApproveCampaign,
                        campaign_id=unreviewed["campaign_id"],
                        expected_version=1,
                        content_reviewed=False,
                    )

                data = await growth_data(await open_context(db, user, slug), slug)
                assert data["workspace_slug"] == slug
                assert [c["code"] for c in data["customers"]] == ["C-1"]
                assert data["customers"][0]["order_count"] == 1
                assert data["customers"][0]["contact"]["phone"] == "081234567"
                assert len(data["conversations"]) == 1
                assert data["conversations"][0]["customer_id"] == customer["customer_id"]
                assert data["leads"] == []
                assert len(data["strategies"]) == 1
                assert len(data["reviews"]) == 1
                assert len(data["observations"]) == 2
                assert len(data["campaigns"]) == 2
                statuses = {row["name"]: row["status"] for row in data["campaigns"]}
                assert statuses == {"Promo Kopi": "approved", "Belum direview": "draft"}
    finally:
        await engine.dispose()


async def test_growth_router_http_contract_and_tenant_isolation() -> None:
    app: FastAPI = create_app()
    app.include_router(growth_router, prefix="/api/v1")
    engine = create_engine(get_settings())
    try:
        async with engine.connect() as connection, connection.begin():
            factory = async_sessionmaker(
                connection, expire_on_commit=False, join_transaction_mode="create_savepoint"
            )
            app.dependency_overrides[get_session_factory] = lambda: factory
            async with AsyncSession(connection, join_transaction_mode="create_savepoint") as db:
                shop = Shop(db)
                await db.flush()
                user = await shop.provision_user()
                other = Shop(db)
                await db.flush()
                stranger = await other.provision_user()
                slug = shop.tenant.slug
                token = _token(user)
                stranger_token = _token(stranger)

                def req_headers() -> dict[str, str]:
                    return {"Authorization": f"Bearer {token}", "Idempotency-Key": str(uuid4())}

                plan_headers = req_headers()

                async with AsyncClient(
                    transport=ASGITransport(app=app), base_url="http://test"
                ) as client:
                    response = await client.get(
                        "/api/v1/growth",
                        params={"workspace_slug": slug},
                        headers={"Authorization": f"Bearer {token}"},
                    )
                    assert response.status_code == 200, response.text
                    payload = response.json()
                    assert payload["data"]["customers"] == []
                    assert payload["request_id"]

                    deadline = (datetime.now(UTC) + timedelta(days=5)).isoformat()
                    plan_body = {
                        "workspace_slug": slug,
                        "baseline_margin": 10.0,
                        "target_margin": 25.0,
                        "deadline": deadline,
                    }
                    response = await client.post(
                        "/api/v1/strategy/requests", json=plan_body, headers=plan_headers
                    )
                    assert response.status_code == 200, response.text
                    plan = response.json()["data"]
                    assert plan["status"] == "planned"
                    assert plan["margin_delta"] == pytest.approx(15.0)

                    retry = await client.post(
                        "/api/v1/strategy/requests", json=plan_body, headers=plan_headers
                    )
                    assert retry.status_code == 200
                    assert retry.json()["data"] == plan

                    stale = await client.post(
                        "/api/v1/strategy/requests",
                        json={**plan_body, "target_margin": 30.0},
                        headers=plan_headers,
                    )
                    assert stale.status_code == 409

                    past = await client.post(
                        "/api/v1/strategy/requests",
                        json={
                            **plan_body,
                            "deadline": (datetime.now(UTC) - timedelta(days=1)).isoformat(),
                        },
                        headers=req_headers(),
                    )
                    assert past.status_code == 409

                    response = await client.post(
                        "/api/v1/customers/requests",
                        json={"workspace_slug": slug, "name": "Siti", "code": "C-9"},
                        headers=req_headers(),
                    )
                    assert response.status_code == 200, response.text
                    customer = response.json()["data"]
                    assert customer["status"] == "active"

                    duplicate = await client.post(
                        "/api/v1/customers/requests",
                        json={"workspace_slug": slug, "name": "Siti", "code": "C-9"},
                        headers=req_headers(),
                    )
                    assert duplicate.status_code == 409

                    response = await client.post(
                        f"/api/v1/customers/{customer['customer_id']}/contact",
                        json={
                            "workspace_slug": slug,
                            "consent": True,
                            "expected_version": 0,
                            "phone": "0811111",
                        },
                        headers=req_headers(),
                    )
                    assert response.status_code == 200, response.text
                    assert response.json()["data"]["version"] == 1

                    response = await client.post(
                        "/api/v1/inbox/requests",
                        json={
                            "workspace_slug": slug,
                            "channel": "whatsapp",
                            "counterparty_number": "0811111",
                        },
                        headers=req_headers(),
                    )
                    assert response.status_code == 200, response.text
                    assert response.json()["data"]["status"] == "linked"

                    response = await client.post(
                        "/api/v1/marketing/requests",
                        json={
                            "workspace_slug": slug,
                            "name": "Kampanye",
                            "objective": "penjualan",
                            "target_audience": "semua",
                            "budget_cap": 50000,
                            "cost": 40000,
                        },
                        headers=req_headers(),
                    )
                    assert response.status_code == 200, response.text
                    campaign = response.json()["data"]
                    assert campaign["status"] == "draft"

                    response = await client.post(
                        f"/api/v1/campaigns/{campaign['campaign_id']}/approval",
                        json={
                            "workspace_slug": slug,
                            "expected_version": 1,
                            "content_reviewed": True,
                        },
                        headers=req_headers(),
                    )
                    assert response.status_code == 200, response.text
                    assert response.json()["data"]["status"] == "approved"

                    response = await client.post(
                        "/api/v1/market-intelligence/requests",
                        json={
                            "workspace_slug": slug,
                            "product": "Kopi",
                            "competitor": "A",
                            "price": 15000,
                            "source": "web",
                        },
                        headers=req_headers(),
                    )
                    assert response.status_code == 200, response.text
                    observation = response.json()["data"]
                    assert observation["status"] == "recorded"

                    response = await client.post(
                        "/api/v1/market/compare",
                        json={
                            "workspace_slug": slug,
                            "observation_ids": [observation["observation_id"]],
                        },
                        headers=req_headers(),
                    )
                    assert response.status_code == 422

                    response = await client.get(
                        "/api/v1/growth",
                        params={"workspace_slug": slug},
                        headers={"Authorization": f"Bearer {token}"},
                    )
                    assert response.status_code == 200
                    data = response.json()["data"]
                    assert [c["code"] for c in data["customers"]] == ["C-9"]
                    assert len(data["strategies"]) == 1
                    assert len(data["campaigns"]) == 1
                    assert len(data["observations"]) == 1
                    assert len(data["conversations"]) == 1
                    assert data["leads"] == []

                    denied = await client.get(
                        "/api/v1/growth",
                        params={"workspace_slug": slug},
                        headers={"Authorization": f"Bearer {stranger_token}"},
                    )
                    assert denied.status_code == 403

                    denied_post = await client.post(
                        "/api/v1/strategy/requests",
                        json=plan_body,
                        headers={
                            "Authorization": f"Bearer {stranger_token}",
                            "Idempotency-Key": str(uuid4()),
                        },
                    )
                    assert denied_post.status_code == 403

                    unknown = await client.get(
                        "/api/v1/growth",
                        params={"workspace_slug": "no-such-workspace"},
                        headers={"Authorization": f"Bearer {token}"},
                    )
                    assert unknown.status_code == 403

                    unauthenticated = await client.get(
                        "/api/v1/growth", params={"workspace_slug": slug}
                    )
                    assert unauthenticated.status_code == 401
    finally:
        await engine.dispose()
