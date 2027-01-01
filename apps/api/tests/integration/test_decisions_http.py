from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from main import create_app
from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.core.dependencies import get_session_factory
from oxii.core.security import Identity, create_session_token, hash_password
from oxii.modules.accounts.models import Tenant, User
from oxii.modules.actions.policy import SetPolicy
from oxii.modules.actions.propose import Propose
from oxii.modules.auth.models import AuthSession
from oxii.modules.foundation.models import Product, ProductPrice
from oxii.modules.workspaces.business_repository import BusinessOwnershipRepository
from tests.integration.workspace_case import Shop

pytestmark = pytest.mark.integration

PASSWORD = "s3cret-reauth"


async def _user_with_password(db: AsyncSession, tenant: Tenant, role: str) -> Identity:
    now = datetime.now(UTC)
    user = User(
        tenant_id=tenant.id,
        email=f"{uuid4()}@example.test",
        role=role,
        password_hash=hash_password(PASSWORD),
        email_verified_at=now,
    )
    db.add(user)
    await db.flush()
    session = AuthSession(user_id=user.id, tenant_id=tenant.id, expires_at=now + timedelta(hours=1))
    db.add(session)
    await db.flush()
    return Identity(user.id, tenant.id, user.email, role, "session", session.id)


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


async def _post(client: AsyncClient, path: str, body: dict, token: str, key: str | None = None):
    return await client.post(
        f"/api/v1/{path}",
        json=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Idempotency-Key": key or str(uuid4()),
        },
    )


async def test_decisions_router_approve_reauth_revision_and_policy_activation() -> None:
    app: FastAPI = create_app()
    settings = get_settings()
    engine = create_engine(settings)
    try:
        async with engine.connect() as connection, connection.begin():
            factory = async_sessionmaker(
                connection, expire_on_commit=False, join_transaction_mode="create_savepoint"
            )
            app.dependency_overrides[get_session_factory] = lambda: factory
            async with AsyncSession(connection, join_transaction_mode="create_savepoint") as db:
                shop = Shop(db)
                await db.flush()
                owner = await _user_with_password(db, shop.tenant, "owner")
                shop.actors["owner"] = owner
                manager = await shop.actor("manager")
                approver = await _user_with_password(db, shop.tenant, "approver")
                stranger_tenant = Tenant(name="Other", slug=str(uuid4()))
                db.add(stranger_tenant)
                await db.flush()
                stranger = await _user_with_password(db, stranger_tenant, "owner")
                slug = shop.tenant.slug
                product = Product(tenant_id=shop.tenant.id, sku="COF", name="Coffee")
                db.add(product)
                await db.flush()
                product_id = product.id
                db.add(
                    ProductPrice(
                        tenant_id=shop.tenant.id,
                        product_id=product_id,
                        amount=18000,
                        effective_at=datetime.now(UTC) - timedelta(days=1),
                    )
                )
                await db.flush()
                await BusinessOwnershipRepository().create_ownership(
                    db, tenant_id=shop.tenant.id, owner_user_id=owner.user_id
                )
                await db.flush()
                await shop.run("owner", SetPolicy, threshold=1000, expected_version=0)
                propose_args = dict(
                    product_id=product_id, amount=500, reason="Promo", expected_version=1
                )
                proposal = await shop.run("manager", Propose, **propose_args)
                action_id = proposal["action_id"]
                high = await shop.run(
                    "manager",
                    Propose,
                    product_id=product_id,
                    amount=5000,
                    reason="Stok besar",
                    expected_version=1,
                )
                third = await shop.run(
                    "manager",
                    Propose,
                    product_id=product_id,
                    amount=100,
                    reason="Koreksi kecil",
                    expected_version=1,
                )
                fourth = await shop.run(
                    "manager",
                    Propose,
                    product_id=product_id,
                    amount=5000,
                    reason="Lainnya",
                    expected_version=1,
                )
                await db.commit()

            tokens = {
                "owner": _token(owner),
                "manager": _token(manager),
                "approver": _token(approver),
                "stranger": _token(stranger),
            }
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                approve_body = {
                    "workspace_slug": slug,
                    "action_id": action_id,
                    "expected_version": 1,
                }
                denied = await _post(client, "decisions/requests", approve_body, tokens["manager"])
                assert denied.status_code == 403

                key = str(uuid4())
                first = await _post(
                    client, "decisions/requests", approve_body, tokens["approver"], key
                )
                assert first.status_code == 200, first.text
                data = first.json()["data"]
                assert data["status"] == "approved"
                assert data["proposal_version"] == 1
                assert data["high_risk"] is False
                assert data["reauthenticated"] is False
                assert data["approver_id"] == str(approver.user_id)

                replay = await _post(
                    client, "decisions/requests", approve_body, tokens["approver"], key
                )
                assert replay.status_code == 200
                assert replay.json()["data"] == data
                conflict = await _post(
                    client,
                    "decisions/requests",
                    {**approve_body, "expected_version": 2},
                    tokens["approver"],
                    key,
                )
                assert conflict.status_code == 409

                high_body = {
                    "workspace_slug": slug,
                    "action_id": high["action_id"],
                    "expected_version": 1,
                }
                no_reauth = await _post(client, "decisions/requests", high_body, tokens["owner"])
                assert no_reauth.status_code == 403

                bad_reauth = await _post(
                    client,
                    "decisions/reauth",
                    {"workspace_slug": slug, "password": "wrong"},
                    tokens["owner"],
                )
                assert bad_reauth.status_code == 403

                reauth = await _post(
                    client,
                    "decisions/reauth",
                    {"workspace_slug": slug, "password": PASSWORD},
                    tokens["owner"],
                )
                assert reauth.status_code == 200, reauth.text
                reauth_token = reauth.json()["data"]["reauth_token"]

                approved = await _post(
                    client,
                    "decisions/requests",
                    {**high_body, "reauth_token": reauth_token},
                    tokens["owner"],
                )
                assert approved.status_code == 200, approved.text
                high_data = approved.json()["data"]
                assert high_data["high_risk"] is True
                assert high_data["reauthenticated"] is True

                reused = await _post(
                    client,
                    "decisions/requests",
                    {**high_body, "reauth_token": reauth_token},
                    tokens["owner"],
                )
                assert reused.status_code == 409
                consumed = await _post(
                    client,
                    "decisions/requests",
                    {
                        "workspace_slug": slug,
                        "action_id": fourth["action_id"],
                        "expected_version": 1,
                        "reauth_token": reauth_token,
                    },
                    tokens["owner"],
                )
                assert consumed.status_code == 403

                revise_body = {
                    "workspace_slug": slug,
                    "expected_version": 1,
                    "reason": "Tambahkan justifikasi diskon",
                }
                revise_key = str(uuid4())
                revised = await _post(
                    client,
                    f"approvals/{third['action_id']}/revision",
                    revise_body,
                    tokens["owner"],
                    revise_key,
                )
                assert revised.status_code == 200, revised.text
                revision_data = revised.json()["data"]
                assert revision_data["status"] == "revision"
                assert revision_data["source_version"] == 1
                assert revision_data["reason"] == "Tambahkan justifikasi diskon"
                replay_revision = await _post(
                    client,
                    f"approvals/{third['action_id']}/revision",
                    revise_body,
                    tokens["owner"],
                    revise_key,
                )
                assert replay_revision.json()["data"] == revision_data
                blocked = await _post(
                    client,
                    "decisions/requests",
                    {
                        "workspace_slug": slug,
                        "action_id": third["action_id"],
                        "expected_version": 1,
                    },
                    tokens["owner"],
                )
                assert blocked.status_code == 409

                bumped = await _post(
                    client,
                    "automation-policy/requests",
                    {"workspace_slug": slug, "threshold": 2000, "expected_version": 1},
                    tokens["owner"],
                )
                assert bumped.status_code == 200, bumped.text
                policies = await client.get(
                    "/api/v1/automation/policies",
                    params={"workspace_slug": slug},
                    headers={"Authorization": f"Bearer {tokens['owner']}"},
                )
                assert policies.status_code == 200
                revisions = {row["version"]: row for row in policies.json()["data"]["revisions"]}
                assert set(revisions) == {1, 2}
                activate = await _post(
                    client,
                    f"automation/policies/{revisions[1]['revision_id']}/activate",
                    {"workspace_slug": slug, "expected_version": 1},
                    tokens["owner"],
                )
                assert activate.status_code == 200, activate.text
                activated = activate.json()["data"]
                assert activated["version"] == 1
                assert activated["threshold"] == 1000

                stale = await _post(
                    client,
                    f"automation/policies/{revisions[1]['revision_id']}/activate",
                    {"workspace_slug": slug, "expected_version": 2},
                    tokens["owner"],
                )
                assert stale.status_code == 409
                forbidden = await _post(
                    client,
                    f"automation/policies/{revisions[1]['revision_id']}/activate",
                    {"workspace_slug": slug, "expected_version": 1},
                    tokens["manager"],
                )
                assert forbidden.status_code == 403

                proposals = await client.get(
                    "/api/v1/decisions/proposals",
                    params={"workspace_slug": slug},
                    headers={"Authorization": f"Bearer {tokens['approver']}"},
                )
                assert proposals.status_code == 200
                payload = proposals.json()["data"]
                statuses = {item["status"] for item in payload["items"]}
                assert statuses == {"approved", "revision", "proposed"}
                decisions = {d["decision"] for d in payload["decisions"]}
                assert {"approved", "revision_requested"} <= decisions

                policies_after = await client.get(
                    "/api/v1/automation/policies",
                    params={"workspace_slug": slug},
                    headers={"Authorization": f"Bearer {tokens['owner']}"},
                )
                assert policies_after.status_code == 200
                policy_payload = policies_after.json()["data"]
                assert policy_payload["active"]["version"] == 1
                assert policy_payload["active"]["threshold"] == 1000
                assert len(policy_payload["revisions"]) == 2
                revision_status = {
                    row["version"]: row["status"] for row in policy_payload["revisions"]
                }
                assert revision_status == {1: "active", 2: "superseded"}

                denied_list = await client.get(
                    "/api/v1/decisions/proposals",
                    params={"workspace_slug": slug},
                    headers={"Authorization": f"Bearer {tokens['stranger']}"},
                )
                assert denied_list.status_code == 403
                denied_decide = await _post(
                    client, "decisions/requests", approve_body, tokens["stranger"]
                )
                assert denied_decide.status_code == 403
    finally:
        await engine.dispose()
