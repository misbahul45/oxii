from __future__ import annotations

import asyncio
import os
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
from sqlalchemy.exc import IntegrityError, ProgrammingError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from main import create_app
from oxii.core.config import get_settings
from oxii.core.dependencies import get_identity, get_session_factory
from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity, create_session_token
from oxii.modules.accounts.models import Tenant, User
from oxii.modules.auth.models import AuthSession
from oxii.modules.foundation.models import (
    Branch,
    BusinessProfile,
    Customer,
    FinancialAccount,
    FinancialTransaction,
    Order,
    OrderItem,
    Payment,
    Product,
    ProductPrice,
    PurchaseOrder,
    PurchaseOrderItem,
    StockBalance,
    StockMove,
    StockReservation,
    Supplier,
)
from oxii.modules.workspace.models import WorkspaceRecord
from oxii.modules.workspaces.business_schemas import (
    BusinessProfileUpdateRequest,
    BusinessProvisionRequest,
    IsolationAuditRequest,
)
from oxii.modules.workspaces.business_service import BusinessService
from oxii.modules.workspaces.models import (
    BusinessOwnership,
    BusinessOwnershipConflict,
    WorkspaceMembership,
    WorkspaceSetting,
)

pytestmark = pytest.mark.integration

SCHEMA_PREFIX = "test_fg04_"

ALL_RLS_TABLES = (
    "business_profiles",
    "branches",
    "customers",
    "products",
    "product_prices",
    "stock_balances",
    "orders",
    "order_items",
    "stock_reservations",
    "stock_moves",
    "payments",
    "suppliers",
    "purchase_orders",
    "purchase_order_items",
    "financial_accounts",
    "financial_transactions",
    "workspace_records",
)


@dataclass
class Actor:
    identity: Identity
    token: str
    tenant_id: uuid.UUID
    user_id: uuid.UUID


@dataclass
class BusinessEnv:
    app: Any
    schema: str
    direct_url: sa.engine.URL
    engine: sa.Engine
    session_factory: async_sessionmaker[AsyncSession]

    def rows(self, sql: str, **params: Any) -> list[dict[str, Any]]:
        with self.engine.connect() as connection:
            result = connection.execute(sa.text(sql), params)
            return [dict(row._mapping) for row in result]

    def scalar(self, sql: str, **params: Any) -> Any:
        with self.engine.connect() as connection:
            return connection.execute(sa.text(sql), params).scalar()

    def execute(self, sql: str, **params: Any) -> None:
        with self.engine.begin() as connection:
            connection.execute(sa.text(sql), params)


@pytest.fixture
def business_env() -> Iterator[BusinessEnv]:
    direct = sa.engine.make_url(os.environ["DATABASE_DIRECT_URL"])
    assert direct.host in {"postgres", "localhost", "127.0.0.1"}
    assert direct.database == "oxii"
    schema = f"{SCHEMA_PREFIX}{uuid.uuid4().hex}"

    admin = sa.create_engine(direct.set(drivername="postgresql+psycopg"))
    with admin.begin() as connection:
        connection.execute(sa.schema.CreateSchema(schema))
        connection.execute(sa.text(f'SET LOCAL search_path TO "{schema}"'))
        config = Config("alembic.ini")
        config.attributes["connection"] = connection
        command.upgrade(config, "head")

    app_engine = create_async_engine(
        os.environ["DATABASE_URL"],
        poolclass=NullPool,
        connect_args={"server_settings": {"search_path": schema}},
    )
    session_factory = async_sessionmaker(app_engine, class_=AsyncSession, expire_on_commit=False)
    probe = sa.create_engine(
        direct.set(drivername="postgresql+psycopg"),
        connect_args={"options": f"-csearch_path={schema}"},
    )
    app = create_app()
    app.dependency_overrides[get_session_factory] = lambda: session_factory
    try:
        yield BusinessEnv(
            app=app,
            schema=schema,
            direct_url=direct.set(drivername="postgresql+psycopg"),
            engine=probe,
            session_factory=session_factory,
        )
    finally:
        asyncio.run(app_engine.dispose())
        probe.dispose()
        with admin.begin() as connection:
            connection.execute(sa.text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        admin.dispose()


async def _create_tenant(env: BusinessEnv, *, name: str = "Toko", status: str = "active") -> Tenant:
    async with env.session_factory() as session, session.begin():
        tenant = Tenant(name=name, slug=f"biz-{uuid.uuid4().hex[:12]}", status=status)
        session.add(tenant)
        await session.flush()
        return tenant


async def _create_actor(
    env: BusinessEnv,
    *,
    tenant_id: uuid.UUID,
    role: str = "user",
    user_status: str = "active",
    membership_role: str | None = None,
    membership_status: str = "active",
    with_membership: bool = False,
    with_workspace_rows: bool = False,
    workspace_name: str = "Toko Awal",
) -> Actor:
    now = datetime.now(UTC)
    email = f"{uuid.uuid4().hex}@example.test"
    async with env.session_factory() as session, session.begin():
        user = User(
            tenant_id=tenant_id,
            email=email,
            role=role,
            status=user_status,
            password_hash="unused",
            email_verified_at=now,
        )
        session.add(user)
        await session.flush()
        if with_membership:
            session.add(
                WorkspaceMembership(
                    tenant_id=tenant_id,
                    user_id=user.id,
                    role=membership_role or role,
                    status=membership_status,
                )
            )
        if with_workspace_rows:
            session.add(
                WorkspaceSetting(
                    tenant_id=tenant_id,
                    timezone="Asia/Jakarta",
                    business_hours={},
                    version=1,
                )
            )
            await session.execute(
                sa.text("SELECT set_config('app.tenant_id', :tid, true)"),
                {"tid": str(tenant_id)},
            )
            session.add(
                BusinessProfile(
                    tenant_id=tenant_id,
                    name=workspace_name,
                    currency="IDR",
                )
            )
            session.add(
                WorkspaceRecord(
                    tenant_id=tenant_id,
                    kind="settings",
                    id=tenant_id,
                    payload={"timezone": "Asia/Jakarta"},
                )
            )
        auth_session = AuthSession(
            user_id=user.id,
            tenant_id=tenant_id,
            expires_at=now + timedelta(hours=2),
        )
        session.add(auth_session)
        await session.flush()
        token = create_session_token(
            user_id=user.id,
            tenant_id=tenant_id,
            email=email,
            role=membership_role or role,
            session_id=auth_session.id,
            secret=get_settings().session_secret_value,
            ttl_seconds=3600,
        )
        identity = Identity(
            user_id=user.id,
            tenant_id=tenant_id,
            email=email,
            role=membership_role or role,
            source="session",
            session_id=auth_session.id,
        )
        return Actor(
            identity=identity,
            token=token,
            tenant_id=tenant_id,
            user_id=user.id,
        )


def _headers(actor: Actor, *, key: str | None = None) -> dict[str, str]:
    headers = {"Authorization": f"Bearer {actor.token}"}
    if key is not None:
        headers["Idempotency-Key"] = key
    return headers


async def _seed_all_rls_rows(
    env: BusinessEnv,
    *,
    tenant_id: uuid.UUID,
    order_unit_price: Decimal,
    tx_amount: Decimal,
    order_count: int = 2,
) -> dict[str, Any]:
    now = datetime.now(UTC)
    async with env.session_factory() as session, session.begin():
        await session.execute(
            sa.text("SELECT set_config('app.tenant_id', :tid, true)"),
            {"tid": str(tenant_id)},
        )
        branch = Branch(
            tenant_id=tenant_id,
            name=f"Cabang {tenant_id.hex[:6]}",
            code=f"BR-{uuid.uuid4().hex[:8]}",
        )
        customer = Customer(
            tenant_id=tenant_id,
            name=f"Pelanggan {tenant_id.hex[:6]}",
            code=f"CUS-{uuid.uuid4().hex[:8]}",
        )
        product = Product(
            tenant_id=tenant_id,
            sku=f"SKU-{uuid.uuid4().hex[:8]}",
            name="Produk Riwayat",
        )
        supplier = Supplier(
            tenant_id=tenant_id,
            code=f"SUP-{uuid.uuid4().hex[:8]}",
            name="Pemasok Utama",
        )
        account = FinancialAccount(
            tenant_id=tenant_id,
            code=f"ACC-{uuid.uuid4().hex[:8]}",
            name="Kas Utama",
        )
        session.add_all([branch, customer, product, supplier, account])
        await session.flush()

        price = ProductPrice(
            tenant_id=tenant_id,
            product_id=product.id,
            amount=order_unit_price,
            effective_at=now,
        )
        stock = StockBalance(
            tenant_id=tenant_id,
            product_id=product.id,
            quantity=Decimal("100.000"),
            reserved=Decimal("2.000"),
        )
        stock_move = StockMove(
            tenant_id=tenant_id,
            product_id=product.id,
            reference=f"MOV-{uuid.uuid4().hex[:8]}",
            quantity=Decimal("5.000"),
        )
        purchase_order = PurchaseOrder(
            tenant_id=tenant_id,
            supplier_id=supplier.id,
            reference=f"PO-{uuid.uuid4().hex[:8]}",
        )
        session.add_all([price, stock, stock_move, purchase_order])
        await session.flush()

        po_item = PurchaseOrderItem(
            tenant_id=tenant_id,
            purchase_order_id=purchase_order.id,
            product_id=product.id,
            quantity=Decimal("10.000"),
            unit_price=order_unit_price,
        )
        session.add(po_item)

        for idx in range(order_count):
            order = Order(
                tenant_id=tenant_id,
                customer_id=customer.id,
                reference=f"ORD-{uuid.uuid4().hex[:8]}-{idx}",
                status="fulfilled",
            )
            session.add(order)
            await session.flush()
            item = OrderItem(
                tenant_id=tenant_id,
                order_id=order.id,
                product_id=product.id,
                quantity=Decimal("2.000"),
                unit_price=order_unit_price,
            )
            session.add(item)
            await session.flush()
            session.add(
                StockReservation(
                    tenant_id=tenant_id,
                    order_item_id=item.id,
                    quantity=Decimal("2.000"),
                    status="consumed",
                )
            )
            session.add(
                Payment(
                    tenant_id=tenant_id,
                    order_id=order.id,
                    reference=f"PAY-{uuid.uuid4().hex[:8]}-{idx}",
                    amount=order_unit_price * 2,
                )
            )
            session.add(
                FinancialTransaction(
                    tenant_id=tenant_id,
                    account_id=account.id,
                    reference=f"TRX-{uuid.uuid4().hex[:8]}-{idx}",
                    amount=tx_amount,
                )
            )
        await session.flush()

        return {
            "orders_count": order_count,
            "tx_count": order_count,
            "order_items_total": order_unit_price * Decimal("2") * Decimal(order_count),
            "payments_total": order_unit_price * Decimal("2") * Decimal(order_count),
            "tx_total": tx_amount * Decimal(order_count),
        }


def _client(env: BusinessEnv) -> AsyncClient:
    return AsyncClient(transport=ASGITransport(app=env.app), base_url="http://test")


def _rls_table(name: str) -> sa.TableClause:
    return sa.table(name, sa.column("tenant_id"))


@pytest.mark.asyncio
async def test_bdd_biz_001_http_concurrent_unprovisioned_creates_single_business(
    business_env: BusinessEnv,
) -> None:
    archived_home = await _create_tenant(business_env, name="Archived Home", status="archived")
    actor = await _create_actor(business_env, tenant_id=archived_home.id, role="user")
    business_env.app.dependency_overrides[get_identity] = lambda: actor.identity
    try:
        async with _client(business_env) as client:
            responses = await asyncio.gather(
                *(
                    client.post(
                        "/api/v1/business",
                        headers={"Idempotency-Key": str(uuid.uuid4())},
                        json={
                            "business_name": f"Toko Baru {i}",
                            "business_category": "retail",
                            "timezone": "Asia/Jakarta",
                            "currency": "IDR",
                        },
                    )
                    for i in range(20)
                )
            )
            assert all(res.status_code == 200 for res in responses)
            payloads = [res.json()["data"] for res in responses]
            business_ids = {item["business_id"] for item in payloads}
            assert len(business_ids) == 1
            assert sum(1 for item in payloads if item["created"]) == 1
            assert sum(1 for item in payloads if not item["created"]) == 19
            created_id = uuid.UUID(next(iter(business_ids)))

            missing_key = await client.post("/api/v1/business", json={"business_name": "No Key"})
            assert missing_key.status_code == 422

            invalid_key = await client.post(
                "/api/v1/business",
                headers={"Idempotency-Key": "   "},
                json={"business_name": "Bad Key"},
            )
            assert invalid_key.status_code == 422
    finally:
        business_env.app.dependency_overrides.pop(get_identity, None)

    assert business_env.scalar("SELECT COUNT(*) FROM tenants WHERE status = 'active'") == 1
    assert business_env.scalar("SELECT COUNT(*) FROM business_ownerships") == 1
    assert (
        business_env.scalar(
            "SELECT COUNT(*) FROM business_profiles WHERE tenant_id = :tid", tid=created_id
        )
        == 1
    )
    assert (
        business_env.scalar(
            "SELECT COUNT(*) FROM workspace_settings WHERE tenant_id = :tid", tid=created_id
        )
        == 1
    )
    assert (
        business_env.scalar(
            "SELECT COUNT(*) FROM workspace_records "
            "WHERE tenant_id = :tid AND kind = 'settings' AND id = :tid",
            tid=created_id,
        )
        == 1
    )


@pytest.mark.asyncio
async def test_bdd_biz_001_http_concurrency_idempotency_and_cross_account_isolation(
    business_env: BusinessEnv,
) -> None:
    tenant_a = await _create_tenant(business_env, name="Usaha A")
    tenant_b = await _create_tenant(business_env, name="Usaha B")
    actor_a = await _create_actor(
        business_env,
        tenant_id=tenant_a.id,
        role="user",
        with_workspace_rows=True,
        workspace_name="Usaha A",
    )
    actor_b = await _create_actor(
        business_env,
        tenant_id=tenant_b.id,
        role="user",
        with_workspace_rows=True,
        workspace_name="Usaha B",
    )

    async with _client(business_env) as client:
        distinct_responses = await asyncio.gather(
            *(
                client.post(
                    "/api/v1/business",
                    headers=_headers(actor_a, key=str(uuid.uuid4())),
                    json={"business_name": f"Usaha A {i}", "business_category": "retail"},
                )
                for i in range(20)
            )
        )
        assert all(res.status_code == 200 for res in distinct_responses)
        resolved_ids = {res.json()["data"]["business_id"] for res in distinct_responses}
        assert resolved_ids == {str(tenant_a.id)}
        assert (
            business_env.scalar(
                "SELECT COUNT(*) FROM business_ownerships WHERE owner_user_id = :uid",
                uid=actor_a.user_id,
            )
            == 1
        )
        assert (
            business_env.scalar(
                "SELECT COUNT(*) FROM business_profiles WHERE tenant_id = :tid",
                tid=tenant_a.id,
            )
            == 1
        )
        assert (
            business_env.scalar(
                "SELECT COUNT(*) FROM workspace_settings WHERE tenant_id = :tid",
                tid=tenant_a.id,
            )
            == 1
        )
        assert (
            business_env.scalar(
                "SELECT COUNT(*) FROM workspace_records "
                "WHERE tenant_id = :tid AND kind = 'settings'",
                tid=tenant_a.id,
            )
            == 1
        )

        same_key = str(uuid.uuid4())
        replay_responses = await asyncio.gather(
            *(
                client.post(
                    "/api/v1/business",
                    headers=_headers(actor_a, key=same_key),
                    json={"business_name": "Usaha A Replay", "business_category": "retail"},
                )
                for _ in range(10)
            )
        )
        assert all(res.status_code == 200 for res in replay_responses)
        assert {res.json()["data"]["business_id"] for res in replay_responses} == {str(tenant_a.id)}

        conflict_res = await client.post(
            "/api/v1/business",
            headers=_headers(actor_a, key=same_key),
            json={"business_name": "Payload Berbeda", "business_category": "services"},
        )
        assert conflict_res.status_code == 409
        assert conflict_res.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"

        for forbidden_field in ("tenant_id", "business_id", "owner_user_id", "role"):
            bad_res = await client.post(
                "/api/v1/business",
                headers=_headers(actor_a, key=str(uuid.uuid4())),
                json={forbidden_field: str(tenant_b.id)},
            )
            assert bad_res.status_code == 422

        get_b = await client.get("/api/v1/profile", headers=_headers(actor_b))
        assert get_b.status_code == 200
        assert get_b.json()["data"]["business_id"] == str(tenant_b.id)
        assert get_b.json()["data"]["owner_user_id"] == str(actor_b.user_id)

        update_b = await client.post(
            "/api/v1/profile",
            headers=_headers(actor_b, key=str(uuid.uuid4())),
            json={"expected_version": 1, "business_name": "Toko B Asli"},
        )
        assert update_b.status_code == 200
        assert update_b.json()["data"]["business_id"] == str(tenant_b.id)

        get_a = await client.get("/api/v1/profile", headers=_headers(actor_a))
        assert get_a.status_code == 200
        assert get_a.json()["data"]["business_id"] == str(tenant_a.id)
        assert get_a.json()["data"]["business_name"] == "Usaha A"


@pytest.mark.asyncio
async def test_bdd_prf_001_profile_sync_partial_update_retired_endpoints_and_audit(
    business_env: BusinessEnv,
) -> None:
    tenant = await _create_tenant(business_env, name="Toko Awal")
    other_tenant = await _create_tenant(business_env, name="Toko Lain")
    actor = await _create_actor(
        business_env, tenant_id=tenant.id, role="user", with_workspace_rows=True
    )

    async with _client(business_env) as client:
        provision_res = await client.post(
            "/api/v1/business",
            headers=_headers(actor, key=str(uuid.uuid4())),
            json={"business_name": "Toko Awal"},
        )
        assert provision_res.status_code == 200
        assert provision_res.json()["data"]["profile"]["version"] == 1

        profile_key = str(uuid.uuid4())
        profile_payload = {
            "expected_version": 1,
            "business_name": "Toko Baru Maju",
            "business_category": "food_beverage",
            "location": "Bandung",
            "description": "Kopi dan roti segar",
            "target_monthly_revenue": "75000000.50",
            "currency": "IDR",
            "timezone": "Asia/Makassar",
            "confirm": True,
        }
        save_res = await client.post(
            "/api/v1/profile",
            headers=_headers(actor, key=profile_key),
            json=profile_payload,
        )
        assert save_res.status_code == 200
        saved = save_res.json()["data"]
        assert saved["business_name"] == "Toko Baru Maju"
        assert saved["business_category"] == "food_beverage"
        assert saved["details"] == {
            "location": "Bandung",
            "description": "Kopi dan roti segar",
            "target_monthly_revenue": "75000000.50",
        }
        assert saved["timezone"] == "Asia/Makassar"
        assert saved["version"] == 2
        assert saved["onboarding_status"] == "CONFIRMED"

        partial_res = await client.post(
            "/api/v1/profile",
            headers=_headers(actor, key=str(uuid.uuid4())),
            json={
                "expected_version": 2,
                "business_name": "Toko Draft",
                "confirm": False,
            },
        )
        assert partial_res.status_code == 200
        partial = partial_res.json()["data"]
        assert partial["business_name"] == "Toko Draft"
        assert partial["onboarding_status"] == "IN_PROGRESS"
        assert partial["version"] == 3
        assert partial["details"] == {
            "location": "Bandung",
            "description": "Kopi dan roti segar",
            "target_monthly_revenue": "75000000.50",
        }

        assert (
            business_env.scalar("SELECT name FROM tenants WHERE id = :tid", tid=tenant.id)
            == "Toko Draft"
        )
        assert (
            business_env.scalar(
                "SELECT name FROM business_profiles WHERE tenant_id = :tid", tid=tenant.id
            )
            == "Toko Draft"
        )
        assert (
            business_env.scalar(
                "SELECT timezone FROM workspace_settings WHERE tenant_id = :tid", tid=tenant.id
            )
            == "Asia/Makassar"
        )
        assert (
            business_env.scalar(
                "SELECT version FROM business_ownerships WHERE tenant_id = :tid", tid=tenant.id
            )
            == 3
        )
        assert (
            business_env.scalar(
                "SELECT payload->>'timezone' FROM workspace_records "
                "WHERE tenant_id = :tid AND kind = 'settings' AND id = :tid",
                tid=tenant.id,
            )
            == "Asia/Makassar"
        )

        replay_res = await client.post(
            "/api/v1/profile",
            headers=_headers(actor, key=profile_key),
            json=profile_payload,
        )
        assert replay_res.status_code == 200
        assert replay_res.json()["data"] == saved

        idem_conflict = await client.post(
            "/api/v1/profile",
            headers=_headers(actor, key=profile_key),
            json={**profile_payload, "business_name": "Beda"},
        )
        assert idem_conflict.status_code == 409
        assert idem_conflict.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"

        stale_res = await client.post(
            "/api/v1/profile",
            headers=_headers(actor, key=str(uuid.uuid4())),
            json={**profile_payload, "expected_version": 1},
        )
        assert stale_res.status_code == 409
        assert stale_res.json()["error"]["code"] == "VERSION_CONFLICT"

        current_res = await client.get("/api/v1/workspaces/current", headers=_headers(actor))
        assert current_res.status_code == 200
        current_version = current_res.json()["data"]["version"]
        assert current_version == 3
        assert current_res.json()["data"]["membership_role"] == actor.identity.role

        patch_res = await client.patch(
            "/api/v1/workspaces/current",
            headers=_headers(actor, key=str(uuid.uuid4())),
            json={"expected_version": current_version, "timezone": "Asia/Jayapura"},
        )
        assert patch_res.status_code == 200
        assert patch_res.json()["data"]["timezone"] == "Asia/Jayapura"
        assert patch_res.json()["data"]["version"] == 4
        assert patch_res.json()["data"]["membership_role"] == actor.identity.role
        assert (
            business_env.scalar(
                "SELECT timezone FROM workspace_settings WHERE tenant_id = :tid",
                tid=tenant.id,
            )
            == "Asia/Jayapura"
        )
        assert (
            business_env.scalar(
                "SELECT payload->>'timezone' FROM workspace_records "
                "WHERE tenant_id = :tid AND kind = 'settings' AND id = :tid",
                tid=tenant.id,
            )
            == "Asia/Jayapura"
        )
        synced_profile = await client.get("/api/v1/profile", headers=_headers(actor))
        assert synced_profile.status_code == 200
        assert synced_profile.json()["data"]["timezone"] == "Asia/Jayapura"
        assert synced_profile.json()["data"]["version"] == 4

        list_res = await client.get("/api/v1/workspaces", headers=_headers(actor))
        assert list_res.status_code == 200
        listed = list_res.json()["data"]
        assert listed["total"] == 1
        assert len(listed["items"]) == 1
        assert listed["items"][0]["id"] == str(tenant.id)
        assert listed["items"][0]["id"] != str(other_tenant.id)

        iso_res = await client.post(
            "/api/v1/isolation",
            headers=_headers(actor, key=str(uuid.uuid4())),
            json={"dry_run": False},
        )
        assert iso_res.status_code == 200
        iso_data = iso_res.json()["data"]
        assert iso_data["ownership_status"] == "verified"
        assert iso_data["business_id"] == str(tenant.id)
        assert iso_data["rls_tables_active"] == 18
        assert iso_data["conflicts"] == []

        retired_calls = [
            client.post(
                "/api/v1/workspace/requests",
                headers=_headers(actor, key=str(uuid.uuid4())),
                json={"slug": "toko-lain"},
            ),
            client.post(
                f"/api/v1/workspaces/{other_tenant.id}/switch",
                headers=_headers(actor, key=str(uuid.uuid4())),
                json={"slug": "toko-lain"},
            ),
            client.post(
                "/api/v1/workspaces",
                headers=_headers(actor, key=str(uuid.uuid4())),
                json={"name": "Tenant Baru", "slug": "tenant-baru-x"},
            ),
            client.get(
                "/api/v1/workspaces/current/members",
                headers=_headers(actor),
            ),
            client.post(
                "/api/v1/workspaces/current/ownership/transfer",
                headers=_headers(actor, key=str(uuid.uuid4())),
                json={"new_owner_user_id": str(uuid.uuid4()), "expected_version": 1},
            ),
        ]
        for res in await asyncio.gather(*retired_calls):
            assert res.status_code == 410
            assert res.json()["error"]["code"] == "WORKSPACE_UNAVAILABLE"

        audit_actions = {
            row["action"]
            for row in business_env.rows(
                "SELECT action FROM audit_logs WHERE tenant_id = :tid",
                tid=tenant.id,
            )
        }
        assert {
            "business.verified.v1",
            "profile.verified.v1",
            "isolation.verified.v1",
        } <= audit_actions


@pytest.mark.asyncio
async def test_bdd_iso_001_dry_run_quarantine_edge_cases_and_inactive_user(
    business_env: BusinessEnv,
) -> None:
    clean_tenant = await _create_tenant(business_env, name="Clean DryRun")
    clean_actor = await _create_actor(business_env, tenant_id=clean_tenant.id, role="user")

    conflict_a = await _create_tenant(business_env, name="Multi A")
    conflict_b = await _create_tenant(business_env, name="Multi B")
    multi_actor = await _create_actor(
        business_env,
        tenant_id=conflict_a.id,
        role="owner",
        membership_role="owner",
        with_membership=True,
    )
    async with business_env.session_factory() as session, session.begin():
        session.add(
            WorkspaceMembership(
                tenant_id=conflict_b.id,
                user_id=multi_actor.user_id,
                role="owner",
                status="active",
            )
        )

    staff_tenant = await _create_tenant(business_env, name="Staff No Membership")
    staff_no_membership = await _create_actor(
        business_env, tenant_id=staff_tenant.id, role="staff", with_membership=False
    )

    taken_tenant = await _create_tenant(business_env, name="Already Owned")
    owner_existing = await _create_actor(business_env, tenant_id=taken_tenant.id, role="user")
    intruder = await _create_actor(business_env, tenant_id=taken_tenant.id, role="user")
    async with business_env.session_factory() as session, session.begin():
        session.add(
            BusinessOwnership(
                tenant_id=taken_tenant.id,
                owner_user_id=owner_existing.user_id,
                ownership_status="verified",
                onboarding_status="CONFIRMED",
                version=1,
            )
        )

    quarantined_tenant = await _create_tenant(business_env, name="Pre Quarantined")
    quarantined_actor = await _create_actor(
        business_env, tenant_id=quarantined_tenant.id, role="user"
    )
    async with business_env.session_factory() as session, session.begin():
        session.add(
            BusinessOwnership(
                tenant_id=quarantined_tenant.id,
                owner_user_id=quarantined_actor.user_id,
                ownership_status="quarantined",
                onboarding_status="IN_PROGRESS",
                version=1,
            )
        )

    inactive_tenant = await _create_tenant(business_env, name="Inactive Tenant")
    inactive_actor = await _create_actor(
        business_env, tenant_id=inactive_tenant.id, role="user", user_status="suspended"
    )

    async with _client(business_env) as client:
        dry_clean = await client.post(
            "/api/v1/isolation",
            headers=_headers(clean_actor, key=str(uuid.uuid4())),
            json={"dry_run": True},
        )
        assert dry_clean.status_code == 200
        assert dry_clean.json()["data"]["ownership_status"] == "verified"
        assert dry_clean.json()["data"]["rls_tables_active"] == 18
        assert (
            business_env.scalar(
                "SELECT COUNT(*) FROM business_ownerships WHERE owner_user_id = :uid",
                uid=clean_actor.user_id,
            )
            == 0
        )

        dry_multi = await client.post(
            "/api/v1/isolation",
            headers=_headers(multi_actor, key=str(uuid.uuid4())),
            json={"dry_run": True},
        )
        assert dry_multi.status_code == 200
        assert dry_multi.json()["data"]["ownership_status"] == "quarantined"
        assert (
            business_env.scalar(
                "SELECT COUNT(*) FROM business_ownership_conflicts WHERE user_id = :uid",
                uid=multi_actor.user_id,
            )
            == 0
        )

        staff_res = await client.post(
            "/api/v1/isolation",
            headers=_headers(staff_no_membership, key=str(uuid.uuid4())),
            json={"dry_run": False},
        )
        assert staff_res.status_code == 200
        assert staff_res.json()["data"]["ownership_status"] == "quarantined"
        assert (
            staff_res.json()["data"]["conflicts"][0]["conflict_type"] == "former_staff_unpromoted"
        )
        assert (
            await client.get("/api/v1/business", headers=_headers(staff_no_membership))
        ).status_code == 403

        taken_res = await client.post(
            "/api/v1/isolation",
            headers=_headers(intruder, key=str(uuid.uuid4())),
            json={"dry_run": False},
        )
        assert taken_res.status_code == 200
        assert taken_res.json()["data"]["ownership_status"] == "quarantined"
        assert taken_res.json()["data"]["conflicts"][0]["conflict_type"] == "multi_owner_tenant"
        assert (await client.get("/api/v1/business", headers=_headers(intruder))).status_code == 403

        q_iso = await client.get("/api/v1/isolation", headers=_headers(quarantined_actor))
        assert q_iso.status_code == 200
        assert q_iso.json()["data"]["ownership_status"] == "quarantined"
        assert (
            await client.get("/api/v1/business", headers=_headers(quarantined_actor))
        ).status_code == 403
        assert (
            await client.post(
                "/api/v1/profile",
                headers=_headers(quarantined_actor, key=str(uuid.uuid4())),
                json={"expected_version": 1, "business_name": "Blocked"},
            )
        ).status_code == 403

    service = BusinessService(settings=get_settings(), session_factory=business_env.session_factory)
    with pytest.raises(ForbiddenError):
        await service.get_business(identity=inactive_actor.identity)
    with pytest.raises(ForbiddenError):
        await service.provision_or_resolve_business(
            identity=inactive_actor.identity,
            body=BusinessProvisionRequest(),
            idempotency_key=str(uuid.uuid4()),
            correlation_id="corr-inactive-1",
        )
    with pytest.raises(ForbiddenError):
        await service.save_profile(
            identity=inactive_actor.identity,
            body=BusinessProfileUpdateRequest(expected_version=1, business_name="Blocked"),
            idempotency_key=str(uuid.uuid4()),
            correlation_id="corr-inactive-2",
        )
    with pytest.raises(ForbiddenError):
        await service.run_isolation_audit(
            identity=inactive_actor.identity,
            body=IsolationAuditRequest(),
            idempotency_key=str(uuid.uuid4()),
            correlation_id="corr-inactive-3",
        )


@pytest.mark.asyncio
async def test_bdd_iso_001_quarantine_multi_business_owner_preserves_history(
    business_env: BusinessEnv,
) -> None:
    tenant_a = await _create_tenant(business_env, name="Bisnis Lama A")
    tenant_b = await _create_tenant(business_env, name="Bisnis Lama B")
    actor = await _create_actor(
        business_env,
        tenant_id=tenant_a.id,
        role="owner",
        membership_role="owner",
        with_membership=True,
    )
    async with business_env.session_factory() as session, session.begin():
        session.add(
            WorkspaceMembership(
                tenant_id=tenant_b.id,
                user_id=actor.user_id,
                role="owner",
                status="active",
            )
        )

    history = await _seed_all_rls_rows(
        business_env,
        tenant_id=tenant_a.id,
        order_unit_price=Decimal("25000"),
        tx_amount=Decimal("50000"),
        order_count=3,
    )

    async with _client(business_env) as client:
        audit_res = await client.post(
            "/api/v1/isolation",
            headers=_headers(actor, key=str(uuid.uuid4())),
            json={"dry_run": False},
        )
        assert audit_res.status_code == 200
        audit_data = audit_res.json()["data"]
        assert audit_data["ownership_status"] == "quarantined"
        assert audit_data["rls_tables_active"] == 18
        assert len(audit_data["conflicts"]) == 1
        assert audit_data["conflicts"][0]["conflict_type"] == "multi_business_owner"
        assert audit_data["conflicts"][0]["status"] == "quarantined"
        assert set(audit_data["conflicts"][0]["candidate_tenant_ids"]) == {
            str(tenant_a.id),
            str(tenant_b.id),
        }

        assert (await client.get("/api/v1/business", headers=_headers(actor))).status_code == 403
        assert (
            await client.post(
                "/api/v1/profile",
                headers=_headers(actor, key=str(uuid.uuid4())),
                json={"expected_version": 1, "business_name": "Blocked"},
            )
        ).status_code == 403
        assert (
            await client.get("/api/v1/workspaces/current", headers=_headers(actor))
        ).status_code == 403
        listed = await client.get("/api/v1/workspaces", headers=_headers(actor))
        assert listed.status_code == 200
        assert listed.json()["data"]["total"] == 0
        assert listed.json()["data"]["items"] == []

    assert (
        business_env.scalar("SELECT COUNT(*) FROM orders WHERE tenant_id = :tid", tid=tenant_a.id)
        == history["orders_count"]
    )
    assert (
        business_env.scalar(
            "SELECT COUNT(*) FROM financial_transactions WHERE tenant_id = :tid", tid=tenant_a.id
        )
        == history["tx_count"]
    )
    assert (
        business_env.scalar(
            "SELECT SUM(quantity * unit_price) FROM order_items WHERE tenant_id = :tid",
            tid=tenant_a.id,
        )
        == history["order_items_total"]
    )
    assert (
        business_env.scalar(
            "SELECT SUM(amount) FROM payments WHERE tenant_id = :tid", tid=tenant_a.id
        )
        == history["payments_total"]
    )
    assert (
        business_env.scalar(
            "SELECT SUM(amount) FROM financial_transactions WHERE tenant_id = :tid",
            tid=tenant_a.id,
        )
        == history["tx_total"]
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("account", "membership"),
    [("staff", "owner"), ("admin", "admin"), ("USER", "owner"), ("owner", "USER")],
)
async def test_conflicting_roles_cannot_claim_business(
    business_env: BusinessEnv, account: str, membership: str
) -> None:
    tenant = await _create_tenant(business_env, name="Conflicting roles")
    actor = await _create_actor(
        business_env,
        tenant_id=tenant.id,
        role=account,
        membership_role=membership,
        with_membership=True,
    )
    service = BusinessService(settings=get_settings(), session_factory=business_env.session_factory)
    with pytest.raises(ForbiddenError):
        await service.get_business(identity=actor.identity)
    assert business_env.scalar("SELECT count(*) FROM business_ownerships") == 0


@pytest.mark.asyncio
async def test_verified_business_rechecks_membership(business_env: BusinessEnv) -> None:
    tenant = await _create_tenant(business_env, name="Membership revoked")
    actor = await _create_actor(
        business_env, tenant_id=tenant.id, role="USER", with_membership=True
    )
    service = BusinessService(settings=get_settings(), session_factory=business_env.session_factory)
    business = await service.get_business(identity=actor.identity)
    assert business.owner_user_id == actor.user_id
    business_env.execute(
        "UPDATE workspace_memberships SET status = 'revoked' WHERE user_id = :uid",
        uid=actor.user_id,
    )
    with pytest.raises(ForbiddenError):
        await service.get_business(identity=actor.identity)


@pytest.mark.asyncio
async def test_bdd_iso_001_quarantine_multi_owner_tenant_and_former_staff(
    business_env: BusinessEnv,
) -> None:
    shared_tenant = await _create_tenant(business_env, name="Bisnis Dua Pemilik")
    owner_1 = await _create_actor(
        business_env,
        tenant_id=shared_tenant.id,
        role="owner",
        membership_role="owner",
        with_membership=True,
    )
    await _create_actor(
        business_env,
        tenant_id=shared_tenant.id,
        role="owner",
        membership_role="owner",
        with_membership=True,
    )

    staff_tenant = await _create_tenant(business_env, name="Bisnis Staf")
    staff_member = await _create_actor(
        business_env,
        tenant_id=staff_tenant.id,
        role="member",
        membership_role="member",
        with_membership=True,
    )
    staff_role = await _create_actor(
        business_env,
        tenant_id=staff_tenant.id,
        role="staff",
        membership_role="staff",
        with_membership=True,
    )

    async with _client(business_env) as client:
        owner_audit = await client.post(
            "/api/v1/isolation",
            headers=_headers(owner_1, key=str(uuid.uuid4())),
            json={"dry_run": False},
        )
        assert owner_audit.status_code == 200
        assert owner_audit.json()["data"]["ownership_status"] == "quarantined"
        assert owner_audit.json()["data"]["conflicts"][0]["conflict_type"] == "multi_owner_tenant"
        assert (await client.get("/api/v1/business", headers=_headers(owner_1))).status_code == 403

        for staff_actor in (staff_member, staff_role):
            res = await client.post(
                "/api/v1/isolation",
                headers=_headers(staff_actor, key=str(uuid.uuid4())),
                json={"dry_run": False},
            )
            assert res.status_code == 200
            assert res.json()["data"]["ownership_status"] == "quarantined"
            assert res.json()["data"]["conflicts"][0]["conflict_type"] == "former_staff_unpromoted"
            assert (
                await client.get("/api/v1/business", headers=_headers(staff_actor))
            ).status_code == 403
            assert (
                business_env.scalar(
                    "SELECT COUNT(*) FROM business_ownerships WHERE owner_user_id = :uid",
                    uid=staff_actor.user_id,
                )
                == 0
            )


@pytest.mark.asyncio
async def test_bdd_iso_001_nobypassrls_all_17_tables_and_with_check_proof(
    business_env: BusinessEnv,
) -> None:
    tenant_a = await _create_tenant(business_env, name="RLS Tenant A")
    tenant_b = await _create_tenant(business_env, name="RLS Tenant B")
    await _create_actor(business_env, tenant_id=tenant_a.id, role="user", with_workspace_rows=True)
    await _create_actor(business_env, tenant_id=tenant_b.id, role="user", with_workspace_rows=True)
    await _seed_all_rls_rows(
        business_env,
        tenant_id=tenant_a.id,
        order_unit_price=Decimal("10000"),
        tx_amount=Decimal("20000"),
        order_count=2,
    )
    await _seed_all_rls_rows(
        business_env,
        tenant_id=tenant_b.id,
        order_unit_price=Decimal("30000"),
        tx_amount=Decimal("60000"),
        order_count=1,
    )

    rls_role = f"rls_probe_{uuid.uuid4().hex[:12]}"
    schema = business_env.schema
    admin_engine = sa.create_engine(business_env.direct_url)
    branches_tbl = sa.table(
        "branches",
        sa.column("id"),
        sa.column("tenant_id"),
        sa.column("name"),
        sa.column("code"),
    )
    profiles_tbl = _rls_table("business_profiles")
    try:
        with admin_engine.begin() as connection:
            connection.execute(sa.text(f'CREATE ROLE "{rls_role}" NOLOGIN NOBYPASSRLS'))
            connection.execute(sa.text(f'GRANT USAGE ON SCHEMA "{schema}" TO "{rls_role}"'))
            connection.execute(
                sa.text(f'GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA "{schema}" TO "{rls_role}"')
            )

        with business_env.engine.connect() as fresh_connection, fresh_connection.begin():
            fresh_connection.execute(sa.text(f'SET LOCAL ROLE "{rls_role}"'))
            for table_name in ALL_RLS_TABLES:
                tbl = _rls_table(table_name)
                count = fresh_connection.execute(
                    sa.select(sa.func.count()).select_from(tbl)
                ).scalar()
                assert count == 0, f"Unset app.tenant_id leaked rows in {table_name}"

        with business_env.engine.connect() as connection:
            with connection.begin():
                connection.execute(sa.text(f'SET LOCAL ROLE "{rls_role}"'))
                connection.execute(
                    sa.text("SELECT set_config('app.tenant_id', :tid, true)"),
                    {"tid": str(tenant_a.id)},
                )
                for table_name in ALL_RLS_TABLES:
                    tbl = _rls_table(table_name)
                    tenant_ids = {
                        row[0] for row in connection.execute(sa.select(tbl.c.tenant_id)).all()
                    }
                    assert tenant_ids == {tenant_a.id}, f"Tenant A isolation failed on {table_name}"

                with pytest.raises(ProgrammingError), connection.begin_nested():
                    connection.execute(
                        sa.insert(branches_tbl).values(
                            id=uuid.uuid4(),
                            tenant_id=tenant_b.id,
                            name="Cross Tenant Branch",
                            code=f"X-{uuid.uuid4().hex[:8]}",
                        )
                    )

                connection.execute(
                    sa.text("SELECT set_config('app.tenant_id', :tid, true)"),
                    {"tid": str(tenant_b.id)},
                )
                for table_name in ALL_RLS_TABLES:
                    tbl = _rls_table(table_name)
                    tenant_ids = {
                        row[0] for row in connection.execute(sa.select(tbl.c.tenant_id)).all()
                    }
                    assert tenant_ids == {tenant_b.id}, f"Tenant B isolation failed on {table_name}"

            with connection.begin():
                connection.execute(sa.text(f'SET LOCAL ROLE "{rls_role}"'))
                assert not connection.execute(
                    sa.text("SELECT current_setting('app.tenant_id', true)")
                ).scalar()
                assert (
                    connection.execute(
                        sa.select(sa.func.count()).select_from(profiles_tbl)
                    ).scalar()
                    == 0
                )

            tx = connection.begin()
            connection.execute(sa.text(f'SET LOCAL ROLE "{rls_role}"'))
            connection.execute(
                sa.text("SELECT set_config('app.tenant_id', :tid, true)"),
                {"tid": str(tenant_a.id)},
            )
            assert (
                connection.execute(sa.select(sa.func.count()).select_from(profiles_tbl)).scalar()
                == 1
            )
            tx.rollback()

            with connection.begin():
                connection.execute(sa.text(f'SET LOCAL ROLE "{rls_role}"'))
                assert not connection.execute(
                    sa.text("SELECT current_setting('app.tenant_id', true)")
                ).scalar()
                assert (
                    connection.execute(
                        sa.select(sa.func.count()).select_from(profiles_tbl)
                    ).scalar()
                    == 0
                )
    finally:
        with admin_engine.begin() as connection:
            connection.execute(
                sa.text(
                    f'REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA "{schema}" FROM "{rls_role}"'
                )
            )
            connection.execute(sa.text(f'REVOKE USAGE ON SCHEMA "{schema}" FROM "{rls_role}"'))
            connection.execute(sa.text(f'DROP ROLE IF EXISTS "{rls_role}"'))
        admin_engine.dispose()


def test_alembic_round_trip_f6a8d3e21b40() -> None:
    direct = sa.engine.make_url(os.environ["DATABASE_DIRECT_URL"])
    schema = f"{SCHEMA_PREFIX}mig_{uuid.uuid4().hex}"
    admin = sa.create_engine(direct.set(drivername="postgresql+psycopg"))
    try:
        with admin.begin() as connection:
            connection.execute(sa.schema.CreateSchema(schema))
            connection.execute(sa.text(f'SET LOCAL search_path TO "{schema}"'))
            config = Config("alembic.ini")
            config.attributes["connection"] = connection

            command.upgrade(config, "e4b7c2d91f30")
            inspector = sa.inspect(connection)
            assert "business_ownerships" not in inspector.get_table_names(schema=schema)
            assert "business_ownership_conflicts" not in inspector.get_table_names(schema=schema)

            command.upgrade(config, "f6a8d3e21b40")
            inspector = sa.inspect(connection)
            assert "business_ownerships" in inspector.get_table_names(schema=schema)
            assert "business_ownership_conflicts" in inspector.get_table_names(schema=schema)

            command.downgrade(config, "e4b7c2d91f30")
            inspector = sa.inspect(connection)
            assert "business_ownerships" not in inspector.get_table_names(schema=schema)
            assert "business_ownership_conflicts" not in inspector.get_table_names(schema=schema)

            command.upgrade(config, "f6a8d3e21b40")
            inspector = sa.inspect(connection)
            assert "business_ownerships" in inspector.get_table_names(schema=schema)
            assert "business_ownership_conflicts" in inspector.get_table_names(schema=schema)
    finally:
        with admin.begin() as connection:
            connection.execute(sa.text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        admin.dispose()


@pytest.mark.asyncio
async def test_database_constraints_reject_invalid_ownership_and_conflicts(
    business_env: BusinessEnv,
) -> None:
    tenant_a = await _create_tenant(business_env, name="Constraint A")
    tenant_b = await _create_tenant(business_env, name="Constraint B")
    actor = await _create_actor(business_env, tenant_id=tenant_a.id, role="user")

    with pytest.raises(IntegrityError):
        async with business_env.session_factory() as session, session.begin():
            session.add(
                BusinessOwnership(
                    tenant_id=tenant_a.id,
                    owner_user_id=actor.user_id,
                    ownership_status="invalid_status",
                    onboarding_status="CONFIRMED",
                    version=1,
                )
            )

    with pytest.raises(IntegrityError):
        async with business_env.session_factory() as session, session.begin():
            session.add(
                BusinessOwnership(
                    tenant_id=tenant_a.id,
                    owner_user_id=actor.user_id,
                    ownership_status="verified",
                    onboarding_status="INVALID_STAGE",
                    version=1,
                )
            )

    with pytest.raises(IntegrityError):
        async with business_env.session_factory() as session, session.begin():
            session.add(
                BusinessOwnership(
                    tenant_id=tenant_a.id,
                    owner_user_id=actor.user_id,
                    ownership_status="verified",
                    onboarding_status="CONFIRMED",
                    version=0,
                )
            )

    async with business_env.session_factory() as session, session.begin():
        session.add(
            BusinessOwnership(
                tenant_id=tenant_a.id,
                owner_user_id=actor.user_id,
                ownership_status="verified",
                onboarding_status="CONFIRMED",
                version=1,
            )
        )

    with pytest.raises(IntegrityError):
        async with business_env.session_factory() as session, session.begin():
            session.add(
                BusinessOwnership(
                    tenant_id=tenant_b.id,
                    owner_user_id=actor.user_id,
                    ownership_status="verified",
                    onboarding_status="CONFIRMED",
                    version=1,
                )
            )

    with pytest.raises(IntegrityError):
        async with business_env.session_factory() as session, session.begin():
            session.add(
                BusinessOwnershipConflict(
                    id=uuid.uuid4(),
                    user_id=actor.user_id,
                    conflict_type="unknown_type",
                    candidate_tenant_ids=[],
                    details={},
                    status="quarantined",
                )
            )

    with pytest.raises(IntegrityError):
        async with business_env.session_factory() as session, session.begin():
            session.add(
                BusinessOwnershipConflict(
                    id=uuid.uuid4(),
                    user_id=actor.user_id,
                    conflict_type="multi_business_owner",
                    candidate_tenant_ids=[],
                    details={},
                    status="open",
                )
            )


@pytest.mark.asyncio
async def test_stakeholder_security_and_adr008_role_hardening(business_env: BusinessEnv) -> None:
    user_tenant = await _create_tenant(business_env, name="ADR008 User Biz")
    user_actor = await _create_actor(
        business_env,
        tenant_id=user_tenant.id,
        role="user",
        with_membership=True,
        membership_role="user",
        with_workspace_rows=True,
    )

    unprov_tenant = await _create_tenant(business_env, name="Archived Old", status="archived")
    unprov_actor = await _create_actor(business_env, tenant_id=unprov_tenant.id, role="user")

    async with business_env.session_factory.begin() as session:
        platform_tenant = Tenant(name="OXII Platform", slug="oxii-platform-internal")
        session.add(platform_tenant)
        await session.flush()
    platform_admin = await _create_actor(
        business_env,
        tenant_id=platform_tenant.id,
        role="ADMIN",
    )

    contested_tenant = await _create_tenant(business_env, name="Contested Biz")
    owner_a = await _create_actor(
        business_env,
        tenant_id=contested_tenant.id,
        role="owner",
        with_membership=True,
        membership_role="owner",
        with_workspace_rows=True,
    )
    owner_b = await _create_actor(
        business_env,
        tenant_id=contested_tenant.id,
        role="owner",
        with_membership=True,
        membership_role="owner",
    )

    preempt_tenant = await _create_tenant(business_env, name="Preempt Guard")
    legit_owner = await _create_actor(
        business_env,
        tenant_id=preempt_tenant.id,
        role="owner",
        with_membership=True,
        membership_role="owner",
        with_workspace_rows=True,
    )
    legacy_nomem = await _create_actor(
        business_env,
        tenant_id=preempt_tenant.id,
        role="user",
        with_membership=False,
    )

    replay_tenant = await _create_tenant(business_env, name="Replay Quarantine")
    replay_actor = await _create_actor(
        business_env,
        tenant_id=replay_tenant.id,
        role="owner",
        with_membership=True,
        membership_role="owner",
        with_workspace_rows=True,
    )
    replay_branch_key = str(uuid.uuid4())

    async with _client(business_env) as client:
        for path in ("/api/v1/business", "/api/v1/profile", "/api/v1/isolation"):
            get_res = await client.get(path, headers=_headers(user_actor))
            assert get_res.headers.get("cache-control") == "no-store"

        branch_create = await client.post(
            "/api/v1/workspaces/current/branches",
            headers=_headers(user_actor, key=str(uuid.uuid4())),
            json={"name": "Cabang User", "code": "USR-01"},
        )
        assert branch_create.status_code == 201
        branch_id = branch_create.json()["data"]["id"]

        branch_update = await client.patch(
            f"/api/v1/workspaces/current/branches/{branch_id}",
            headers=_headers(user_actor, key=str(uuid.uuid4())),
            json={"name": "Cabang User Baru", "code": "USR-02"},
        )
        assert branch_update.status_code == 200
        assert branch_update.json()["data"]["code"] == "USR-02"

        archive_res = await client.post(
            "/api/v1/workspaces/current/archive",
            headers=_headers(user_actor, key=str(uuid.uuid4())),
            json={"expected_version": 1},
        )
        assert archive_res.status_code == 200
        assert archive_res.json()["data"]["version"] == 2
        ownership_ver = business_env.scalar(
            "SELECT version FROM business_ownerships WHERE owner_user_id = :uid",
            uid=user_actor.user_id,
        )
        assert ownership_ver == 2

        business_env.app.dependency_overrides[get_identity] = lambda: unprov_actor.identity
        try:
            prov_res = await client.post(
                "/api/v1/business",
                headers={"Idempotency-Key": str(uuid.uuid4())},
                json={
                    "business_name": "Fresh Biz",
                    "business_category": "retail",
                    "timezone": "Asia/Jakarta",
                    "currency": "IDR",
                },
            )
        finally:
            business_env.app.dependency_overrides.pop(get_identity, None)
        assert prov_res.status_code == 200
        new_biz_id = uuid.UUID(prov_res.json()["data"]["business_id"])
        updated_home = business_env.scalar(
            "SELECT tenant_id FROM users WHERE id = :uid",
            uid=unprov_actor.user_id,
        )
        assert updated_home == new_biz_id

        admin_get = await client.get("/api/v1/business", headers=_headers(platform_admin))
        assert admin_get.status_code == 403
        admin_post = await client.post(
            "/api/v1/business",
            headers=_headers(platform_admin, key=str(uuid.uuid4())),
            json={
                "business_name": "Illegal Admin Biz",
                "business_category": "retail",
                "timezone": "Asia/Jakarta",
                "currency": "IDR",
            },
        )
        assert admin_post.status_code == 403
        admin_branch = await client.post(
            "/api/v1/workspaces/current/branches",
            headers=_headers(platform_admin, key=str(uuid.uuid4())),
            json={"name": "Nope", "code": "ADM-01"},
        )
        assert admin_branch.status_code == 403
        admin_archive = await client.post(
            "/api/v1/workspaces/current/archive",
            headers=_headers(platform_admin, key=str(uuid.uuid4())),
            json={"expected_version": 1},
        )
        assert admin_archive.status_code == 403

        assert (
            await client.post(
                "/api/v1/workspaces/current/branches",
                headers=_headers(owner_a, key=str(uuid.uuid4())),
                json={"name": "Blocked A", "code": "BLK-A"},
            )
        ).status_code == 403
        assert (
            await client.patch(
                f"/api/v1/workspaces/current/branches/{branch_id}",
                headers=_headers(owner_b, key=str(uuid.uuid4())),
                json={"name": "Blocked B", "code": "BLK-B"},
            )
        ).status_code == 403
        assert (
            await client.post(
                "/api/v1/workspaces/current/archive",
                headers=_headers(owner_a, key=str(uuid.uuid4())),
                json={"expected_version": 1},
            )
        ).status_code == 403
        contested_status = business_env.scalar(
            "SELECT status FROM tenants WHERE id = :tid",
            tid=contested_tenant.id,
        )
        assert contested_status == "active"

        preempt_res = await client.post(
            "/api/v1/business",
            headers=_headers(legacy_nomem, key=str(uuid.uuid4())),
            json={
                "business_name": "Hijack Attempt",
                "business_category": "retail",
                "timezone": "Asia/Jakarta",
                "currency": "IDR",
            },
        )
        assert preempt_res.status_code == 403
        preempt_owned = business_env.scalar(
            "SELECT COUNT(*) FROM business_ownerships WHERE owner_user_id = :uid",
            uid=legacy_nomem.user_id,
        )
        assert preempt_owned == 0
        iso_res = await client.post(
            "/api/v1/isolation",
            headers=_headers(legacy_nomem, key=str(uuid.uuid4())),
            json={"dry_run": False},
        )
        assert iso_res.status_code == 200
        assert iso_res.json()["data"]["ownership_status"] == "quarantined"
        preempt_conflict = business_env.scalar(
            "SELECT conflict_type FROM business_ownership_conflicts WHERE user_id = :uid",
            uid=legacy_nomem.user_id,
        )
        assert preempt_conflict == "multi_owner_tenant"
        legit_res = await client.get("/api/v1/business", headers=_headers(legit_owner))
        assert legit_res.status_code == 200
        assert uuid.UUID(legit_res.json()["data"]["business_id"]) == preempt_tenant.id

        first_branch = await client.post(
            "/api/v1/workspaces/current/branches",
            headers=_headers(replay_actor, key=replay_branch_key),
            json={"name": "Before Quarantine", "code": "RPL-01"},
        )
        assert first_branch.status_code == 201
        business_env.execute(
            "UPDATE business_ownerships SET ownership_status = 'quarantined' "
            "WHERE owner_user_id = :uid",
            uid=replay_actor.user_id,
        )
        replay_after_quarantine = await client.post(
            "/api/v1/workspaces/current/branches",
            headers=_headers(replay_actor, key=replay_branch_key),
            json={"name": "Before Quarantine", "code": "RPL-01"},
        )
        assert replay_after_quarantine.status_code == 403

        iso_replay_key = str(uuid.uuid4())
        iso_replay_tenant = await _create_tenant(business_env, name="Iso Replay Biz")
        iso_replay_actor = await _create_actor(
            business_env,
            tenant_id=iso_replay_tenant.id,
            role="owner",
            with_membership=True,
            membership_role="owner",
            with_workspace_rows=True,
        )
        first_iso = await client.post(
            "/api/v1/isolation",
            headers=_headers(iso_replay_actor, key=iso_replay_key),
            json={"dry_run": False},
        )
        assert first_iso.status_code == 200
        assert first_iso.headers.get("cache-control") == "no-store"
        assert first_iso.json()["data"]["ownership_status"] == "verified"
        iso_audit_before = business_env.scalar(
            "SELECT COUNT(*) FROM audit_logs WHERE tenant_id = :tid "
            "AND action = 'isolation.verified.v1'",
            tid=iso_replay_tenant.id,
        )
        assert iso_audit_before == 1

        second_owned = await _create_tenant(business_env, name="Iso Replay Extra")
        async with business_env.session_factory() as session, session.begin():
            session.add(
                WorkspaceMembership(
                    tenant_id=second_owned.id,
                    user_id=iso_replay_actor.user_id,
                    role="owner",
                    status="active",
                )
            )
        business_env.execute(
            "DELETE FROM business_ownerships WHERE owner_user_id = :uid",
            uid=iso_replay_actor.user_id,
        )
        replayed_iso = await client.post(
            "/api/v1/isolation",
            headers=_headers(iso_replay_actor, key=iso_replay_key),
            json={"dry_run": False},
        )
        assert replayed_iso.status_code == 200
        assert replayed_iso.headers.get("cache-control") == "no-store"
        assert replayed_iso.json()["data"]["ownership_status"] == "quarantined"
        assert replayed_iso.json()["data"]["business_id"] is None
        iso_conflict = business_env.scalar(
            "SELECT conflict_type FROM business_ownership_conflicts WHERE user_id = :uid",
            uid=iso_replay_actor.user_id,
        )
        assert iso_conflict == "multi_business_owner"
        iso_audit_after = business_env.scalar(
            "SELECT COUNT(*) FROM audit_logs WHERE tenant_id = :tid "
            "AND action = 'isolation.verified.v1'",
            tid=iso_replay_tenant.id,
        )
        assert iso_audit_after == 1

        quarantined_audit_count = business_env.scalar(
            "SELECT COUNT(*) FROM audit_logs WHERE tenant_id = :tid "
            "AND action = 'isolation.verified.v1'",
            tid=preempt_tenant.id,
        )
        assert quarantined_audit_count == 0

        race_tenant = await _create_tenant(business_env, name="Race Same Tenant")
        race_user_a = await _create_actor(
            business_env, tenant_id=race_tenant.id, role="user", with_workspace_rows=True
        )
        race_user_b = await _create_actor(business_env, tenant_id=race_tenant.id, role="user")
        race_results = await asyncio.gather(
            client.post(
                "/api/v1/business",
                headers=_headers(race_user_a, key=str(uuid.uuid4())),
                json={
                    "business_name": "Race A",
                    "business_category": "retail",
                    "timezone": "Asia/Jakarta",
                    "currency": "IDR",
                },
            ),
            client.post(
                "/api/v1/business",
                headers=_headers(race_user_b, key=str(uuid.uuid4())),
                json={
                    "business_name": "Race B",
                    "business_category": "retail",
                    "timezone": "Asia/Jakarta",
                    "currency": "IDR",
                },
            ),
        )
        race_statuses = sorted(res.status_code for res in race_results)
        assert race_statuses == [200, 403]
        assert all(
            res.headers.get("cache-control") == "no-store"
            for res in race_results
            if res.status_code == 200
        )
        race_owners_count = business_env.scalar(
            "SELECT COUNT(*) FROM business_ownerships WHERE tenant_id = :tid",
            tid=race_tenant.id,
        )
        assert race_owners_count == 1

        post_prof_actor = await _create_actor(
            business_env,
            tenant_id=(await _create_tenant(business_env, name="Post Header Biz")).id,
            role="owner",
            with_membership=True,
            membership_role="owner",
            with_workspace_rows=True,
        )
        hdr_biz = await client.post(
            "/api/v1/business",
            headers=_headers(post_prof_actor, key=str(uuid.uuid4())),
            json={
                "business_name": "Post Header Biz",
                "business_category": "retail",
                "timezone": "Asia/Jakarta",
                "currency": "IDR",
            },
        )
        assert hdr_biz.status_code == 200
        assert hdr_biz.headers.get("cache-control") == "no-store"
        hdr_prof = await client.post(
            "/api/v1/profile",
            headers=_headers(post_prof_actor, key=str(uuid.uuid4())),
            json={"expected_version": 1, "business_name": "Post Header Biz 2", "confirm": True},
        )
        assert hdr_prof.status_code == 200
        assert hdr_prof.headers.get("cache-control") == "no-store"
