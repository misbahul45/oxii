import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import insert
from sqlalchemy.exc import DBAPIError

from oxii.core.security import hash_password
from oxii.modules.accounts.models import Tenant, User
from oxii.modules.billing import service
from oxii.modules.billing.models import SubscriptionRecord
from oxii.modules.billing.seed import seed_plans
from tests.integration.test_auth_lifecycle import (
    PASSWORD,
    AuthEnv,
    _bearer,
    _key,
    _register_verified,
    auth_env,
    login,
    sent_emails,
)

__all__ = ["auth_env", "sent_emails"]
pytestmark = pytest.mark.integration
path = "/api/v1/subscriptions"
current = f"{path}/current"
trial_plan_id = "30000000-0000-4000-8000-000000000001"
starter_plan_id = "30000000-0000-4000-8000-000000000002"
professional_plan_id = "30000000-0000-4000-8000-000000000003"


@pytest.fixture
def seeded(auth_env: AuthEnv) -> AuthEnv:
    asyncio.run(seed_plans(auth_env.session_factory))
    return auth_env


@pytest.fixture
def admin(seeded: AuthEnv) -> dict[str, str]:
    tenant_id = uuid4()
    with seeded.engine.begin() as db:
        db.execute(
            insert(Tenant).values(id=tenant_id, name="Platform", slug="oxii-platform-internal")
        )
        db.execute(
            insert(User).values(
                tenant_id=tenant_id,
                email="subscriptions-admin@example.test",
                role="ADMIN",
                email_verified_at=datetime.now(UTC),
                password_hash=hash_password(PASSWORD),
            )
        )
    return _bearer(login(seeded.client, "subscriptions-admin@example.test").json()["data"]["token"])


def business(seeded: AuthEnv, sent_emails: list[dict[str, str]]) -> dict[str, str]:
    email, token, _ = _register_verified(seeded, sent_emails)
    headers = _bearer(token)
    provision = seeded.client.post(
        "/api/v1/business",
        headers={**headers, "Idempotency-Key": _key()},
        json={"business_name": f"Toko {uuid4().hex}"},
    )
    assert provision.status_code == 200, provision.json()
    business_id = provision.json()["data"]["business_id"]
    user_id = seeded.scalar("SELECT id FROM users WHERE email = :email", email=email)
    return {"headers": headers, "business_id": business_id, "user_id": user_id, "email": email}


def start_trial(seeded: AuthEnv, actor: dict[str, str]) -> dict[str, Any]:
    response = seeded.client.post(
        path, headers={**actor["headers"], "Idempotency-Key": _key()}, json={}
    )
    assert response.status_code == 200, response.json()
    return response.json()["data"]


def subscription_rows(seeded: AuthEnv, business_id: str) -> list[dict[str, Any]]:
    return seeded.rows(
        "SELECT id, status, plan_id, plan_version, version, period_start, period_end "
        "FROM billing_subscriptions WHERE business_id = :business_id "
        "ORDER BY period_start, created_at",
        business_id=UUID(business_id),
    )


def test_subscription_authorization_and_trial_lifecycle(
    seeded: AuthEnv, admin: dict[str, str], sent_emails: list[dict[str, str]]
) -> None:
    client = seeded.client
    assert client.get(current).status_code == 401
    assert client.post(path, json={}).status_code == 401
    assert client.get(current, headers=admin).status_code == 403
    assert client.post(path, headers=admin, json={}).status_code == 403
    _email, token, _ = _register_verified(seeded, sent_emails)
    unprovisioned = _bearer(token)
    assert client.get(current, headers=unprovisioned).status_code == 403

    actor = business(seeded, sent_emails)
    headers = actor["headers"]
    assert client.get(current, headers=headers).status_code == 404
    assert client.post(path, headers=headers, json={}).status_code == 422

    key = _key()
    created = client.post(path, headers={**headers, "Idempotency-Key": key}, json={})
    assert created.status_code == 200, created.json()
    data = created.json()["data"]
    assert data["scheduled"] is None
    assert data["subscription"]["status"] == "TRIALING"
    assert data["subscription"]["plan_id"] == trial_plan_id
    assert data["subscription"]["plan_version"] == 1
    assert data["subscription"]["version"] == 1
    assert len(subscription_rows(seeded, actor["business_id"])) == 1

    replay = client.post(path, headers={**headers, "Idempotency-Key": key}, json={})
    assert replay.status_code == 200
    assert replay.json()["data"] == data
    again = client.post(path, headers={**headers, "Idempotency-Key": _key()}, json={})
    assert again.status_code == 200
    assert (
        again.json()["data"]["subscription"]["subscription_id"]
        == data["subscription"]["subscription_id"]
    )
    assert len(subscription_rows(seeded, actor["business_id"])) == 1

    resolved = client.get(current, headers=headers)
    assert resolved.headers["cache-control"] == "no-store"
    payload = resolved.json()["data"]
    assert payload["subscription"] == data["subscription"]
    assert payload["plan"]["code"] == "TRIAL"
    assert payload["plan"]["entitlements"][0]["quota_limit"] == "50"
    assert payload["quota"] == [
        {
            "metric_code": "AI_REQUEST",
            "used": 0,
            "limit": 50,
            "remaining": 50,
            "window_start": payload["quota"][0]["window_start"],
            "window_end": payload["quota"][0]["window_end"],
        }
    ]
    window_start = datetime.fromisoformat(payload["quota"][0]["window_start"])
    window_end = datetime.fromisoformat(payload["quota"][0]["window_end"])
    now = datetime.now(UTC)
    assert window_start <= now < window_end
    assert (window_end - window_start).days in {28, 29, 30, 31}

    trial_period_end = datetime.fromisoformat(data["subscription"]["period_end"])
    assert timedelta(days=13) < trial_period_end - now < timedelta(days=15)
    seeded.execute(
        "UPDATE billing_subscriptions SET period_start = now() - interval '15 days', "
        "period_end = now() - interval '1 day' WHERE id = :subscription_id",
        subscription_id=UUID(data["subscription"]["subscription_id"]),
    )
    expired = client.get(current, headers=headers).json()["data"]
    assert expired["quota"] == []
    assert expired["subscription"]["status"] == "EXPIRED"


def test_two_businesses_keep_separate_subscriptions(
    seeded: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    first = business(seeded, sent_emails)
    second = business(seeded, sent_emails)
    first_trial = start_trial(seeded, first)
    assert seeded.client.get(current, headers=second["headers"]).status_code == 404
    second_trial = start_trial(seeded, second)
    assert (
        first_trial["subscription"]["subscription_id"]
        != second_trial["subscription"]["subscription_id"]
    )
    assert (
        seeded.client.get(current, headers=first["headers"]).json()["data"]["subscription"][
            "subscription_id"
        ]
        == first_trial["subscription"]["subscription_id"]
    )
    assert {
        str(row["business_id"])
        for row in seeded.rows("SELECT business_id FROM billing_subscriptions")
    } == {
        first["business_id"],
        second["business_id"],
    }
    assert (
        seeded.client.get(current, headers=second["headers"]).json()["data"]["subscription"][
            "subscription_id"
        ]
        == second_trial["subscription"]["subscription_id"]
    )


def test_checkout_closes_the_trial_and_opens_a_paid_period(
    seeded: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    actor = business(seeded, sent_emails)
    headers = actor["headers"]
    trial = start_trial(seeded, actor)
    checkout = {
        "plan_id": starter_plan_id,
        "plan_version": 1,
        "expected_version": 1,
    }
    key = _key()
    paid = seeded.client.post(path, headers={**headers, "Idempotency-Key": key}, json=checkout)
    assert paid.status_code == 200, paid.json()
    data = paid.json()["data"]
    assert data["subscription"]["status"] == "PENDING_PAYMENT"
    assert seeded.client.get(current, headers=headers).json()["data"]["quota"] == []
    assert data["subscription"]["plan_id"] == starter_plan_id
    assert data["subscription"]["plan_version"] == 1
    assert data["subscription"]["version"] == 1
    assert data["subscription"]["subscription_id"] != trial["subscription"]["subscription_id"]

    rows = subscription_rows(seeded, actor["business_id"])
    assert len(rows) == 2
    closed, opened = rows
    assert closed["status"] == "EXPIRED"
    assert str(closed["id"]) == trial["subscription"]["subscription_id"]
    assert closed["version"] == 2
    assert closed["period_end"] == opened["period_start"]
    assert opened["status"] == "PENDING_PAYMENT"
    assert str(opened["plan_id"]) == starter_plan_id
    assert opened["period_end"] == service.add_months(opened["period_start"], 1)

    assert (
        seeded.client.get(current, headers=headers).json()["data"]["subscription"]
        == data["subscription"]
    )
    replay = seeded.client.post(path, headers={**headers, "Idempotency-Key": key}, json=checkout)
    assert replay.status_code == 200
    assert replay.json()["data"] == data
    assert len(subscription_rows(seeded, actor["business_id"])) == 2
    conflict = seeded.client.post(
        path,
        headers={**headers, "Idempotency-Key": key},
        json=dict(checkout, plan_id=professional_plan_id),
    )
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"
    stale = seeded.client.post(
        path,
        headers={**headers, "Idempotency-Key": _key()},
        json=dict(checkout, expected_version=99),
    )
    assert stale.status_code == 409
    assert stale.json()["error"]["code"] == "VERSION_CONFLICT"
    assert (
        seeded.client.post(
            path, headers={**headers, "Idempotency-Key": _key()}, json=checkout
        ).status_code
        == 409
    )
    trial_checkout = seeded.client.post(
        path,
        headers={**headers, "Idempotency-Key": _key()},
        json=dict(checkout, plan_id=trial_plan_id),
    )
    assert trial_checkout.status_code == 422


def test_plan_change_takes_effect_at_the_next_period(
    seeded: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    actor = business(seeded, sent_emails)
    headers = actor["headers"]
    start_trial(seeded, actor)
    checkout = {
        "plan_id": starter_plan_id,
        "plan_version": 1,
        "expected_version": 1,
    }
    paid = seeded.client.post(
        path, headers={**headers, "Idempotency-Key": _key()}, json=checkout
    ).json()["data"]
    subscription_id = paid["subscription"]["subscription_id"]
    business_id = actor["business_id"]

    async def activate() -> Any:
        return await service.verify_payment(
            seeded.session_factory,
            UUID(business_id),
            UUID(subscription_id),
            1,
        )

    active = asyncio.run(activate())
    assert active.status == "ACTIVE"
    assert active.version == 2

    change = {
        "plan_id": professional_plan_id,
        "plan_version": 1,
        "expected_version": 2,
    }
    scheduled = seeded.client.post(
        path, headers={**headers, "Idempotency-Key": _key()}, json=change
    )
    assert scheduled.status_code == 200, scheduled.json()
    data = scheduled.json()["data"]
    assert data["subscription"]["status"] == "ACTIVE"
    assert data["scheduled"]["status"] == "PENDING_PAYMENT"
    assert data["scheduled"]["plan_id"] == professional_plan_id
    assert data["scheduled"]["period_start"] == data["subscription"]["period_end"]
    assert data["scheduled"]["subscription_id"] != subscription_id

    rows = subscription_rows(seeded, business_id)
    assert len(rows) == 3
    running, upcoming = rows[1], rows[2]
    assert running["status"] == "ACTIVE"
    assert upcoming["period_start"] == running["period_end"]
    assert upcoming["status"] == "PENDING_PAYMENT"
    assert str(running["plan_id"]) == starter_plan_id
    assert str(upcoming["plan_id"]) == professional_plan_id

    resolved = seeded.client.get(current, headers=headers).json()["data"]
    assert resolved["subscription"]["subscription_id"] == subscription_id
    assert resolved["scheduled"]["plan_id"] == professional_plan_id
    assert resolved["plan"]["code"] == "STARTER"
    assert resolved["quota"][0]["limit"] == 500

    second_change = seeded.client.post(
        path,
        headers={**headers, "Idempotency-Key": _key()},
        json=dict(change, plan_id=starter_plan_id, expected_version=3),
    )
    assert second_change.status_code == 409
    assert second_change.json()["error"]["code"] == "VERSION_CONFLICT"

    overlapping = SubscriptionRecord(
        business_id=UUID(business_id),
        plan_id=UUID(starter_plan_id),
        plan_version=1,
        status="ACTIVE",
        version=1,
        period_start=datetime.now(UTC) - timedelta(days=1),
        period_end=datetime.now(UTC) + timedelta(days=1),
        reason="Overlapping probe",
        request_id="overlap-probe",
    )

    async def insert_overlapping() -> None:
        async with seeded.session_factory.begin() as db:
            db.add(overlapping)

    with pytest.raises(DBAPIError, match="billing_no_overlapping_active_periods"):
        asyncio.run(insert_overlapping())


def test_service_transitions_follow_the_state_machine(
    seeded: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    actor = business(seeded, sent_emails)
    start_trial(seeded, actor)
    checkout = {
        "plan_id": starter_plan_id,
        "plan_version": 1,
        "expected_version": 1,
    }
    paid = seeded.client.post(
        path, headers={**actor["headers"], "Idempotency-Key": _key()}, json=checkout
    ).json()["data"]
    subscription_id = paid["subscription"]["subscription_id"]
    business_id = UUID(actor["business_id"])
    factory = seeded.session_factory

    async def call(operation: Any, expected_version: int) -> Any:
        return await operation(factory, business_id, subscription_id, expected_version)

    pending = asyncio.run(call(service.verify_payment, 1))
    assert pending.status == "ACTIVE"
    assert pending.version == 2
    duplicate = asyncio.run(call(service.verify_payment, 1))
    assert duplicate.status == "ACTIVE"
    assert duplicate.version == 2

    past_due = asyncio.run(call(service.fail_payment, 2))
    assert past_due.status == "PAST_DUE"
    assert past_due.version == 3
    recovered = asyncio.run(call(service.recover_payment, 3))
    assert recovered.status == "ACTIVE"
    assert recovered.version == 4
    canceled = asyncio.run(call(service.cancel_subscription, 4))
    assert canceled.status == "CANCELED"
    assert canceled.version == 5

    with pytest.raises(service.VersionConflictError, match="cannot move"):
        asyncio.run(call(service.recover_payment, 5))
    with pytest.raises(service.VersionConflictError, match="has not ended"):
        asyncio.run(call(service.expire_subscription, 5))

    seeded.execute(
        "UPDATE billing_subscriptions "
        "SET period_start = now() - interval '2 hours', period_end = now() - interval '1 hour' "
        "WHERE id = :subscription_id",
        subscription_id=UUID(subscription_id),
    )
    with pytest.raises(service.VersionConflictError, match="cannot move"):
        asyncio.run(call(service.verify_payment, 5))
    expired = asyncio.run(call(service.expire_subscription, 5))
    assert expired.status == "EXPIRED"
    assert expired.version == 6
    duplicate_expire = asyncio.run(call(service.expire_subscription, 6))
    assert duplicate_expire.status == "EXPIRED"
    assert duplicate_expire.version == 6
    with pytest.raises(service.VersionConflictError, match="cannot move"):
        asyncio.run(call(service.recover_payment, 6))


def test_confirmed_commands_and_history(
    seeded: AuthEnv, sent_emails: list[dict[str, str]], admin: dict[str, str]
) -> None:
    client = seeded.client
    assert client.get(path, headers=admin).status_code == 403
    actor = business(seeded, sent_emails)
    headers = actor["headers"]
    other = business(seeded, sent_emails)["headers"]
    trial = {"action": "START_TRIAL", "confirm": True, "expected_version": 0}
    keys = [str(uuid4()), str(uuid4())]

    def start(key: str) -> int:
        response = client.post(path, headers={**headers, "Idempotency-Key": key}, json=trial)
        return response.status_code

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(start, keys)) == [200, 409]
    overview = client.get(path, headers=headers).json()["data"]
    assert overview["current"]["subscription"]["status"] == "TRIALING"
    assert len(overview["plans"]) == 4
    assert len(overview["history"]) == 1
    assert client.get(path, headers=other).json()["data"]["history"] == []
    cancel = {"action": "CANCEL_AT_PERIOD_END", "expected_version": 1, "confirm": True}
    request = {**headers, "Idempotency-Key": str(uuid4())}
    for bad in ({"confirm": 1}, {"confirm": False}, {"status": "ACTIVE"}, {"plan_version": 1}):
        assert client.post(path, headers=request, json=cancel | bad).status_code == 422
    saved = client.post(path, headers=request, json=cancel)
    assert saved.status_code == 200
    assert client.post(path, headers=request, json=cancel).json()["data"] == saved.json()["data"]
    assert (
        client.post(path, headers=request, json=trial).json()["error"]["code"]
        == "IDEMPOTENCY_CONFLICT"
    )
    result = client.get(path, headers=headers).json()["data"]
    assert result["cancel_at_period_end"]
    assert result["current"]["quota"] == overview["current"]["quota"]
    assert len(result["history"]) == 2
    with pytest.raises(DBAPIError, match="append-only"):
        seeded.execute("DELETE FROM billing_subscription_commands")


def test_confirmed_change_requires_payment(
    seeded: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    actor = business(seeded, sent_emails)
    start_trial(seeded, actor)
    headers = {**actor["headers"], "Idempotency-Key": str(uuid4())}
    change = {
        "action": "CHANGE_PLAN",
        "plan_id": starter_plan_id,
        "plan_version": 1,
        "expected_version": 1,
        "confirm": True,
    }
    result = seeded.client.post(path, headers=headers, json=change)
    assert result.status_code == 200
    assert result.json()["data"]["subscription"]["status"] == "PENDING_PAYMENT"
    assert seeded.client.get(current, headers=headers).json()["data"]["quota"] == []
    subscription_id = UUID(result.json()["data"]["subscription"]["subscription_id"])
    for operation in (service.fail_payment, service.cancel_subscription):
        with pytest.raises(service.VersionConflictError):
            asyncio.run(
                operation(seeded.session_factory, UUID(actor["business_id"]), subscription_id, 1)
            )
    assert seeded.client.get(current, headers=headers).json()["data"]["quota"] == []
    seeded.execute(
        "UPDATE billing_subscriptions SET period_start=now()-interval '2 days', "
        "period_end=now()-interval '1 day' WHERE status='PENDING_PAYMENT'"
    )
    with pytest.raises(service.VersionConflictError):
        asyncio.run(
            service.verify_payment(
                seeded.session_factory,
                UUID(actor["business_id"]),
                UUID(result.json()["data"]["subscription"]["subscription_id"]),
                1,
            )
        )


def test_cancel_preserves_paid_quota_only_until_end(
    seeded: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    actor = business(seeded, sent_emails)
    start_trial(seeded, actor)
    headers = {**actor["headers"], "Idempotency-Key": str(uuid4())}
    change = {
        "action": "CHANGE_PLAN",
        "plan_id": starter_plan_id,
        "plan_version": 1,
        "expected_version": 1,
        "confirm": True,
    }
    client = seeded.client
    pending = client.post(path, headers=headers, json=change).json()["data"]
    subscription_id = UUID(pending["subscription"]["subscription_id"])
    asyncio.run(
        service.verify_payment(
            seeded.session_factory, UUID(actor["business_id"]), subscription_id, 1
        )
    )
    cancel = {"action": "CANCEL_AT_PERIOD_END", "confirm": True, "expected_version": 2}
    key = {**actor["headers"], "Idempotency-Key": str(uuid4())}
    assert client.post(path, headers=key, json=cancel).status_code == 200
    active = client.get(path, headers=headers).json()["data"]
    assert active["current"]["subscription"]["status"] == "ACTIVE"
    assert active["current"]["quota"][0]["limit"] == 500
    assert client.post(path, headers=headers, json=change).json()["data"] == pending
    seeded.execute(
        "UPDATE billing_subscriptions SET period_start=now()-interval '1 day', "
        "period_end=now() WHERE id=:sid",
        sid=subscription_id,
    )
    ended = client.get(path, headers=headers).json()["data"]
    assert not ended["cancel_at_period_end"]
    assert ended["current"]["subscription"]["status"] == "EXPIRED"
    assert ended["current"]["quota"] == []


def test_subscription_migration_double_upgrade_and_round_trip(seeded: AuthEnv) -> None:
    with seeded.engine.begin() as db:
        config = Config("alembic.ini")
        config.attributes["connection"] = db
        command.upgrade(config, "head")
        command.upgrade(config, "head")
        command.downgrade(config, "b7c31a9d524e")
        command.upgrade(config, "head")
    assert seeded.scalar("SELECT count(*) FROM billing_subscriptions") == 0
    assert seeded.scalar("SELECT count(*) FROM billing_usage_records") == 0
    assert seeded.scalar("SELECT count(*) FROM billing_subscription_commands") == 0
