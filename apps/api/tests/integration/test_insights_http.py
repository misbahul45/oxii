from datetime import UTC, datetime, time, timedelta
from uuid import uuid4

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.api.exception_handlers import register_exception_handlers
from oxii.api.insights_router import router as insights_router
from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.core.dependencies import get_session_factory
from oxii.core.security import Identity, create_session_token
from oxii.modules.accounts.models import Tenant, User
from oxii.modules.auth.models import AuthSession
from oxii.modules.workspace.models import WorkspaceRecord
from oxii.modules.workspace.operations import ConfigureWorkspace
from tests.integration.test_insights import seed_business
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


async def _post(
    client: AsyncClient, path: str, body: dict, token: str | None, key: str | None = None
):
    headers = {"Idempotency-Key": key or str(uuid4())}
    if token is not None:
        headers["Authorization"] = f"Bearer {token}"
    return await client.post(f"/api/v1/{path.lstrip('/')}", json=body, headers=headers)


def _app(factory) -> FastAPI:
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(insights_router, prefix="/api/v1")
    app.dependency_overrides[get_session_factory] = lambda: factory
    return app


async def test_insights_http_full_flow_and_rejections() -> None:
    settings = get_settings()
    engine = create_engine(settings)
    try:
        async with engine.connect() as connection, connection.begin():
            factory = async_sessionmaker(
                connection, expire_on_commit=False, join_transaction_mode="create_savepoint"
            )
            app = _app(factory)
            async with AsyncSession(connection, join_transaction_mode="create_savepoint") as db:
                shop = Shop(db)
                user = await shop.provision_user()
                slug = shop.tenant.slug
                tenant = shop.tenant.id
                seeded = await seed_business(db, tenant)
                await db.flush()
                await shop.run("USER", ConfigureWorkspace, timezone="UTC")
                token = _token(user)

                stranger_tenant = Tenant(name="Other", slug=str(uuid4()))
                db.add(stranger_tenant)
                await db.flush()
                now = datetime.now(UTC)
                stranger_user = User(
                    tenant_id=stranger_tenant.id,
                    email=f"{uuid4()}@example.test",
                    role="USER",
                    password_hash="unused",
                    email_verified_at=now,
                )
                db.add(stranger_user)
                await db.flush()
                stranger_session = AuthSession(
                    user_id=stranger_user.id,
                    tenant_id=stranger_tenant.id,
                    expires_at=now + timedelta(hours=1),
                )
                db.add(stranger_session)
                await db.flush()
                from oxii.modules.workspaces.business_repository import BusinessOwnershipRepository
                from oxii.modules.workspaces.models import WorkspaceMembership

                db.add(
                    WorkspaceMembership(
                        tenant_id=stranger_tenant.id, user_id=stranger_user.id, role="USER"
                    )
                )
                await BusinessOwnershipRepository().create_ownership(
                    db, tenant_id=stranger_tenant.id, owner_user_id=stranger_user.id
                )
                await db.flush()
                stranger = _token(
                    Identity(
                        stranger_user.id,
                        stranger_tenant.id,
                        stranger_user.email,
                        "USER",
                        "session",
                        stranger_session.id,
                    )
                )
                account_id = str(seeded.account.id)
                product_id = str(seeded.product.id)
                await db.commit()

            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                day = seeded.day.isoformat()
                prev_day = seeded.prev_day.isoformat()
                next_day = (seeded.day + timedelta(days=1)).isoformat()

                response = await _post(
                    client,
                    "/finance/requests",
                    {
                        "workspace_slug": slug,
                        "account_id": account_id,
                        "reference": "EXP-1",
                        "amount": 25000,
                    },
                    token,
                )
                assert response.status_code == 200, response.text
                expense = response.json()["data"]
                assert expense["status"] == "posted" and expense["amount"] == -25000
                assert "request_id" in response.json()

                replay = await _post(
                    client,
                    "/finance/requests",
                    {
                        "workspace_slug": slug,
                        "account_id": account_id,
                        "reference": "EXP-1",
                        "amount": 25000,
                    },
                    token,
                    key=None,
                )
                assert replay.status_code == 409

                income = await _post(
                    client,
                    "/finance/income",
                    {
                        "workspace_slug": slug,
                        "account_id": account_id,
                        "reference": "INC-1",
                        "amount": 50000,
                        "currency": "IDR",
                        "effective_at": day,
                        "category": "sales",
                    },
                    token,
                )
                assert income.status_code == 200, income.text
                assert income.json()["data"]["status"] == "recorded"

                metric = await _post(
                    client,
                    "/analytics/requests",
                    {
                        "workspace_slug": slug,
                        "day": day,
                    },
                    token,
                )
                assert metric.status_code == 200, metric.text
                metric_data = metric.json()["data"]
                assert metric_data["status"] == "computed" and metric_data["value"] == 25000
                await _post(
                    client, "/analytics/requests", {"workspace_slug": slug, "day": prev_day}, token
                )

                card = await _post(
                    client,
                    "/command-center/requests",
                    {
                        "workspace_slug": slug,
                        "period_start": prev_day,
                        "period_end": next_day,
                    },
                    token,
                )
                assert card.status_code == 200, card.text
                assert card.json()["data"]["value"] == 35000
                assert card.json()["data"]["source"] == "metric_snapshots"

                reversed_resp = await _post(
                    client,
                    "/command-center/requests",
                    {
                        "workspace_slug": slug,
                        "period_start": next_day,
                        "period_end": prev_day,
                    },
                    token,
                )
                assert reversed_resp.status_code == 409

                saved = await _post(
                    client,
                    "/command-center/period",
                    {
                        "workspace_slug": slug,
                        "period_start": prev_day,
                        "period_end": next_day,
                    },
                    token,
                )
                assert saved.status_code == 200, saved.text
                assert saved.json()["data"]["status"] == "saved"
                assert saved.json()["data"]["timezone"] == "UTC"

                comparison = await _post(
                    client,
                    "/analytics/period-comparison",
                    {
                        "workspace_slug": slug,
                        "baseline_start": prev_day,
                        "baseline_end": day,
                        "current_start": day,
                        "current_end": next_day,
                    },
                    token,
                )
                assert comparison.status_code == 200, comparison.text
                assert comparison.json()["data"]["change"] == 15000

                frozen = await _post(
                    client,
                    "/digital-twin/requests",
                    {
                        "workspace_slug": slug,
                        "day": day,
                    },
                    token,
                )
                assert frozen.status_code == 200, frozen.text
                frozen_data = frozen.json()["data"]
                assert frozen_data["status"] == "frozen"
                prev_frozen = await _post(
                    client,
                    "/digital-twin/requests",
                    {
                        "workspace_slug": slug,
                        "day": prev_day,
                    },
                    token,
                )
                prev_frozen_data = prev_frozen.json()["data"]

                snap_cmp = await _post(
                    client,
                    "/digital-twin/snapshots/compare",
                    {
                        "workspace_slug": slug,
                        "baseline_id": prev_frozen_data["snapshot_id"],
                        "current_id": frozen_data["snapshot_id"],
                    },
                    token,
                )
                assert snap_cmp.status_code == 200, snap_cmp.text
                assert snap_cmp.json()["data"]["deltas"][0]["delta"] == 15000

                scenario = await _post(
                    client,
                    "/sandbox/requests",
                    {
                        "workspace_slug": slug,
                        "product_id": product_id,
                    },
                    token,
                )
                assert scenario.status_code == 200, scenario.text
                scenario_data = scenario.json()["data"]
                assert scenario_data["margin_delta"] == 1800
                scenario20 = await _post(
                    client,
                    "/sandbox/requests",
                    {
                        "workspace_slug": slug,
                        "product_id": product_id,
                        "price_change_percent": 20,
                    },
                    token,
                )
                scn_cmp = await _post(
                    client,
                    "/sandbox/scenarios/compare",
                    {
                        "workspace_slug": slug,
                        "scenario_ids": [
                            scenario_data["scenario_id"],
                            scenario20.json()["data"]["scenario_id"],
                        ],
                    },
                    token,
                )
                assert scn_cmp.status_code == 200, scn_cmp.text
                assert len(scn_cmp.json()["data"]["scenarios"]) == 2

                start = datetime.combine(seeded.day, time.min, tzinfo=UTC)
                execution_id = uuid4()
                async with AsyncSession(connection, join_transaction_mode="create_savepoint") as db:
                    db.add(
                        WorkspaceRecord(
                            tenant_id=tenant,
                            kind="execution",
                            id=execution_id,
                            payload={
                                "status": "completed",
                                "completed_at": (start - timedelta(hours=1)).isoformat(),
                                "action_id": str(uuid4()),
                            },
                        )
                    )
                    await db.flush()
                    await db.commit()

                outcome = await _post(
                    client,
                    "/outcome/requests",
                    {
                        "workspace_slug": slug,
                        "execution_id": str(execution_id),
                        "metric_id": metric_data["metric_id"],
                        "target": 20000,
                    },
                    token,
                )
                assert outcome.status_code == 200, outcome.text
                outcome_data = outcome.json()["data"]
                assert outcome_data["status"] == "completed" and outcome_data["delta"] == 5000

                feedback = await _post(
                    client,
                    "/outcomes/feedback",
                    {
                        "workspace_slug": slug,
                        "outcome_id": outcome_data["outcome_id"],
                        "feedback": "Worked",
                    },
                    token,
                )
                assert feedback.status_code == 200, feedback.text
                assert feedback.json()["data"]["status"] == "recorded"

                insights = await client.get(
                    "/api/v1/insights",
                    params={"workspace_slug": slug},
                    headers={"Authorization": f"Bearer {token}"},
                )
                assert insights.status_code == 200, insights.text
                data = insights.json()["data"]
                for key in (
                    "accounts",
                    "transactions",
                    "orders",
                    "products",
                    "snapshots",
                    "metrics",
                    "scenarios",
                    "outcomes",
                    "feedback",
                    "cards",
                    "summary_period",
                    "setup",
                    "workspace",
                ):
                    assert key in data
                assert data["setup"]["required"] is False
                assert data["accounts"][0]["balance"] == 25000

                no_auth = await _post(
                    client,
                    "/finance/requests",
                    {
                        "workspace_slug": slug,
                        "account_id": account_id,
                        "reference": "EXP-2",
                        "amount": 100,
                    },
                    None,
                )
                assert no_auth.status_code == 401

                forbidden = await _post(
                    client,
                    "/finance/requests",
                    {
                        "workspace_slug": slug,
                        "account_id": account_id,
                        "reference": "EXP-3",
                        "amount": 100,
                    },
                    stranger,
                )
                assert forbidden.status_code == 403

                bad_slug = await client.get(
                    "/api/v1/insights",
                    params={"workspace_slug": "nope"},
                    headers={"Authorization": f"Bearer {token}"},
                )
                assert bad_slug.status_code == 403

                key = str(uuid4())
                first = await _post(
                    client,
                    "/command-center/requests",
                    {
                        "workspace_slug": slug,
                        "period_start": prev_day,
                        "period_end": next_day,
                    },
                    token,
                    key=key,
                )
                second = await _post(
                    client,
                    "/command-center/requests",
                    {
                        "workspace_slug": slug,
                        "period_start": prev_day,
                        "period_end": next_day,
                    },
                    token,
                    key=key,
                )
                assert first.status_code == 200 and second.json()["data"] == first.json()["data"]
                conflict = await _post(
                    client,
                    "/command-center/requests",
                    {
                        "workspace_slug": slug,
                        "period_start": prev_day,
                        "period_end": day,
                    },
                    token,
                    key=key,
                )
                assert conflict.status_code == 409
    finally:
        await engine.dispose()


async def test_insights_http_first_use_setup_flag_on_empty_business() -> None:
    settings = get_settings()
    engine = create_engine(settings)
    try:
        async with engine.connect() as connection, connection.begin():
            factory = async_sessionmaker(
                connection, expire_on_commit=False, join_transaction_mode="create_savepoint"
            )
            app = _app(factory)
            async with AsyncSession(connection, join_transaction_mode="create_savepoint") as db:
                shop = Shop(db)
                user = await shop.provision_user()
                slug = shop.tenant.slug
                await db.flush()
                await db.commit()
                token = _token(user)
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                response = await client.get(
                    "/api/v1/insights",
                    params={"workspace_slug": slug},
                    headers={"Authorization": f"Bearer {token}"},
                )
                assert response.status_code == 200, response.text
                data = response.json()["data"]
                assert data["setup"]["required"] is True
                assert "configure_timezone" in data["setup"]["missing"]
                assert data["accounts"] == []
                assert data["summary_period"] is None
    finally:
        await engine.dispose()
