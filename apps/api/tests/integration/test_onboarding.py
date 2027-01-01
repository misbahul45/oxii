from __future__ import annotations

import asyncio
import uuid

import pytest

from oxii.api.onboarding_router import router
from tests.integration.test_business_two_role import (
    Actor,
    BusinessEnv,
    _client,
    _create_actor,
    _create_tenant,
    _headers,
)
from tests.integration.test_business_two_role import business_env as business_env

pytestmark = pytest.mark.integration


@pytest.fixture
def onboarding_env(business_env: BusinessEnv) -> BusinessEnv:
    paths = {getattr(route, "path", None) for route in business_env.app.routes}
    if "/api/v1/onboarding/profile" not in paths:
        business_env.app.include_router(router, prefix="/api/v1")
    return business_env


async def _user_actor(env: BusinessEnv, tenant_id: uuid.UUID, name: str) -> Actor:
    return await _create_actor(
        env,
        tenant_id=tenant_id,
        role="USER",
        membership_role="USER",
        with_membership=True,
        with_workspace_rows=True,
        workspace_name=name,
    )


def _manual_payload(version: int = 1) -> dict[str, object]:
    return {
        "expected_version": version,
        "business_name": "Toko Maju",
        "business_category": "food_beverage",
        "location": "Bandung",
        "target_monthly_revenue": "75000000.50",
    }


def _confirmation_payload(version: int = 1) -> dict[str, object]:
    return {
        "expected_version": version,
        "business_category": "services",
        "target_monthly_revenue": "100000000",
    }


@pytest.mark.asyncio
async def test_onb_002_manual_draft_readback_replay_and_atomic_rejection(
    onboarding_env: BusinessEnv,
) -> None:
    tenant = await _create_tenant(onboarding_env, name="Toko Awal")
    actor = await _user_actor(onboarding_env, tenant.id, "Toko Awal")
    key = str(uuid.uuid4())
    payload = _manual_payload()

    async with _client(onboarding_env) as client:
        saved_response = await client.post(
            "/api/v1/onboarding/profile",
            headers=_headers(actor, key=key),
            json=payload,
        )
        assert saved_response.status_code == 200, saved_response.text
        assert saved_response.headers["cache-control"] == "no-store"
        saved = saved_response.json()["data"]
        assert saved["status"] == "draft"
        assert saved["profile"]["business_name"] == "Toko Maju"
        assert saved["profile"]["business_category"] == "food_beverage"
        assert saved["profile"]["details"]["location"] == "Bandung"
        assert saved["profile"]["details"]["target_monthly_revenue"] == "75000000.50"
        assert saved["profile"]["onboarding_status"] == "IN_PROGRESS"
        assert saved["profile"]["version"] == 2

        readback_response = await client.get("/api/v1/onboarding/profile", headers=_headers(actor))
        assert readback_response.status_code == 200
        assert readback_response.json()["data"] == saved

        replay_response = await client.post(
            "/api/v1/onboarding/profile",
            headers={**_headers(actor, key=key), "x-request-id": "req-onb-replay-0001"},
            json=payload,
        )
        assert replay_response.status_code == 200
        assert replay_response.json()["data"] == saved
        assert replay_response.json()["request_id"] == "req-onb-replay-0001"

        conflict_response = await client.post(
            "/api/v1/onboarding/profile",
            headers=_headers(actor, key=key),
            json={**payload, "business_name": "Nama Berbeda"},
        )
        assert conflict_response.status_code == 409
        assert conflict_response.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"

        invalid_response = await client.post(
            "/api/v1/onboarding/profile",
            headers=_headers(actor, key=str(uuid.uuid4())),
            json={**_manual_payload(version=2), "location": "   "},
        )
        assert invalid_response.status_code == 422

    assert onboarding_env.scalar("SELECT name FROM tenants WHERE id = :tid", tid=tenant.id) == (
        "Toko Maju"
    )
    ownership = onboarding_env.rows(
        "SELECT business_category, location, target_monthly_revenue, "
        "onboarding_status, version FROM business_ownerships WHERE tenant_id = :tid",
        tid=tenant.id,
    )[0]
    assert ownership == {
        "business_category": "food_beverage",
        "location": "Bandung",
        "target_monthly_revenue": "75000000.50",
        "onboarding_status": "IN_PROGRESS",
        "version": 2,
    }
    assert (
        onboarding_env.scalar(
            "SELECT COUNT(*) FROM audit_logs WHERE tenant_id = :tid "
            "AND action = 'profile.verified.v1'",
            tid=tenant.id,
        )
        == 1
    )
    assert (
        onboarding_env.scalar(
            "SELECT COUNT(*) FROM workspace_idempotency_records "
            "WHERE actor_user_id = :uid AND idempotency_key = :key",
            uid=actor.user_id,
            key=key,
        )
        == 1
    )


@pytest.mark.asyncio
async def test_onb_001_confirmation_preserves_profile_and_replay_returns_original_version(
    onboarding_env: BusinessEnv,
) -> None:
    tenant = await _create_tenant(onboarding_env, name="Toko Awal")
    actor = await _user_actor(onboarding_env, tenant.id, "Toko Awal")
    manual_key = str(uuid.uuid4())
    confirmation_key = str(uuid.uuid4())

    async with _client(onboarding_env) as client:
        manual_response = await client.post(
            "/api/v1/onboarding/profile",
            headers=_headers(actor, key=manual_key),
            json=_manual_payload(),
        )
        assert manual_response.status_code == 200
        manual = manual_response.json()["data"]

        negative_response = await client.post(
            "/api/v1/onboarding/requests",
            headers=_headers(actor, key=str(uuid.uuid4())),
            json={**_confirmation_payload(version=2), "target_monthly_revenue": "-1"},
        )
        assert negative_response.status_code == 422
        unchanged_response = await client.get("/api/v1/onboarding/profile", headers=_headers(actor))
        assert unchanged_response.json()["data"] == manual

        confirmed_response = await client.post(
            "/api/v1/onboarding/requests",
            headers=_headers(actor, key=confirmation_key),
            json=_confirmation_payload(version=2),
        )
        assert confirmed_response.status_code == 200, confirmed_response.text
        confirmed = confirmed_response.json()["data"]
        assert confirmed["status"] == "confirmed"
        assert confirmed["profile"]["onboarding_status"] == "CONFIRMED"
        assert confirmed["profile"]["business_name"] == "Toko Maju"
        assert confirmed["profile"]["details"]["location"] == "Bandung"
        assert confirmed["profile"]["business_category"] == "services"
        assert confirmed["profile"]["details"]["target_monthly_revenue"] == "100000000"
        assert confirmed["profile"]["version"] == 3

        stale_response = await client.post(
            "/api/v1/onboarding/requests",
            headers=_headers(actor, key=str(uuid.uuid4())),
            json=_confirmation_payload(version=2),
        )
        assert stale_response.status_code == 409
        assert stale_response.json()["error"]["code"] == "VERSION_CONFLICT"

        old_replay_response = await client.post(
            "/api/v1/onboarding/profile",
            headers=_headers(actor, key=manual_key),
            json=_manual_payload(),
        )
        assert old_replay_response.status_code == 200
        assert old_replay_response.json()["data"] == manual

        current_response = await client.get("/api/v1/onboarding/profile", headers=_headers(actor))
        assert current_response.json()["data"] == confirmed

    for event in ("onboarding.profile_saved.v1", "onboarding.confirmed.v1"):
        assert (
            onboarding_env.scalar(
                "SELECT COUNT(*) FROM audit_logs WHERE tenant_id = :tid AND action = :event",
                tid=tenant.id,
                event=event,
            )
            == 1
        )

    assert (
        onboarding_env.scalar(
            "SELECT version FROM business_ownerships WHERE tenant_id = :tid", tid=tenant.id
        )
        == 3
    )


@pytest.mark.asyncio
async def test_onb_same_key_concurrent_retry_has_one_effect(onboarding_env: BusinessEnv) -> None:
    tenant = await _create_tenant(onboarding_env, name="Toko Awal")
    actor = await _user_actor(onboarding_env, tenant.id, "Toko Awal")
    key = str(uuid.uuid4())

    async with _client(onboarding_env) as client:
        responses = await asyncio.gather(
            *(
                client.post(
                    "/api/v1/onboarding/profile",
                    headers=_headers(actor, key=key),
                    json=_manual_payload(),
                )
                for _ in range(8)
            )
        )

    assert all(response.status_code == 200 for response in responses)
    payloads = [response.json()["data"] for response in responses]
    assert all(payload == payloads[0] for payload in payloads)
    assert payloads[0]["profile"]["version"] == 2
    assert (
        onboarding_env.scalar(
            "SELECT version FROM business_ownerships WHERE tenant_id = :tid", tid=tenant.id
        )
        == 2
    )
    assert (
        onboarding_env.scalar(
            "SELECT COUNT(*) FROM audit_logs WHERE tenant_id = :tid "
            "AND action = 'profile.verified.v1'",
            tid=tenant.id,
        )
        == 1
    )


@pytest.mark.asyncio
async def test_onb_002_draft_rejects_invalid_target_without_partial_effect(
    onboarding_env: BusinessEnv,
) -> None:
    tenant = await _create_tenant(onboarding_env, name="Toko Uji Target")
    actor = await _user_actor(onboarding_env, tenant.id, "Toko Uji Target")
    audit_before = onboarding_env.scalar(
        "SELECT COUNT(*) FROM audit_logs WHERE tenant_id = :tid", tid=tenant.id
    )
    idempotency_before = onboarding_env.scalar(
        "SELECT COUNT(*) FROM workspace_idempotency_records WHERE actor_user_id = :uid",
        uid=actor.user_id,
    )

    async with _client(onboarding_env) as client:
        before = await client.get("/api/v1/onboarding/profile", headers=_headers(actor))
        assert before.status_code == 200
        snapshot = before.json()["data"]

        for invalid_target in ("-1", "abc", "1,5", ""):
            response = await client.post(
                "/api/v1/onboarding/profile",
                headers=_headers(actor, key=str(uuid.uuid4())),
                json={**_manual_payload(), "target_monthly_revenue": invalid_target},
            )
            assert response.status_code == 422, (invalid_target, response.text)

        after = await client.get("/api/v1/onboarding/profile", headers=_headers(actor))
        assert after.json()["data"] == snapshot

    assert (
        onboarding_env.scalar(
            "SELECT version FROM business_ownerships WHERE tenant_id = :tid", tid=tenant.id
        )
        == 1
    )
    assert (
        onboarding_env.scalar(
            "SELECT COUNT(*) FROM audit_logs WHERE tenant_id = :tid", tid=tenant.id
        )
        == audit_before
    )
    assert (
        onboarding_env.scalar(
            "SELECT COUNT(*) FROM workspace_idempotency_records WHERE actor_user_id = :uid",
            uid=actor.user_id,
        )
        == idempotency_before
    )


@pytest.mark.asyncio
async def test_onb_owner_only_rejection_does_not_change_owner_record(
    onboarding_env: BusinessEnv,
) -> None:
    tenant = await _create_tenant(onboarding_env, name="Toko Pemilik")
    owner = await _create_actor(
        onboarding_env,
        tenant_id=tenant.id,
        role="owner",
        membership_role="owner",
        with_membership=True,
        with_workspace_rows=True,
        workspace_name="Toko Pemilik",
    )
    intruder = await _create_actor(
        onboarding_env,
        tenant_id=tenant.id,
        role="member",
        membership_role="member",
        with_membership=True,
    )

    async with _client(onboarding_env) as client:
        owner_response = await client.get("/api/v1/onboarding/profile", headers=_headers(owner))
        assert owner_response.status_code == 200
        assert owner_response.headers["cache-control"] == "no-store"

        forbidden_response = await client.post(
            "/api/v1/onboarding/profile",
            headers=_headers(intruder, key=str(uuid.uuid4())),
            json=_manual_payload(),
        )
        assert forbidden_response.status_code == 403
        assert forbidden_response.headers["cache-control"] == "no-store"

        spoofed_response = await client.post(
            "/api/v1/onboarding/profile",
            headers=_headers(owner, key=str(uuid.uuid4())),
            json={**_manual_payload(), "business_id": str(uuid.uuid4())},
        )
        assert spoofed_response.status_code == 422

    assert onboarding_env.scalar("SELECT name FROM tenants WHERE id = :tid", tid=tenant.id) == (
        "Toko Pemilik"
    )
    assert (
        onboarding_env.scalar(
            "SELECT version FROM business_ownerships WHERE owner_user_id = :uid",
            uid=owner.user_id,
        )
        == 1
    )
    assert (
        onboarding_env.scalar(
            "SELECT COUNT(*) FROM workspace_idempotency_records WHERE actor_user_id = :uid",
            uid=intruder.user_id,
        )
        == 0
    )
