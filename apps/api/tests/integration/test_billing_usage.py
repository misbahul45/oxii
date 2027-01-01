import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import pytest
from sqlalchemy import func, select

from oxii.modules.billing import service
from oxii.modules.billing.models import PlanRecord, SubscriptionRecord, UsageRecord
from oxii.modules.billing.schemas import PlanEntitlement
from oxii.modules.billing.seed import initial_plans, seed_plans
from oxii.modules.orchestration.usage import UsageOperation
from tests.integration.test_auth_lifecycle import (
    AuthEnv,
    _bearer,
    _key,
    _register_verified,
    auth_env,
    sent_emails,
)

__all__ = ["auth_env", "sent_emails"]
pytestmark = pytest.mark.integration
usage_path = "/api/v1/usage"
current = "/api/v1/subscriptions/current"


@pytest.fixture
def seeded(auth_env: AuthEnv) -> AuthEnv:
    asyncio.run(seed_plans(auth_env.session_factory))
    return auth_env


def business(seeded: AuthEnv, sent_emails: list[dict[str, str]]) -> dict[str, Any]:
    email, token, _ = _register_verified(seeded, sent_emails)
    headers = _bearer(token)
    provision = seeded.client.post(
        "/api/v1/business",
        headers={**headers, "Idempotency-Key": _key()},
        json={"business_name": f"Toko {uuid4().hex}"},
    )
    assert provision.status_code == 200, provision.json()
    return {
        "headers": headers,
        "business_id": provision.json()["data"]["business_id"],
        "user_id": seeded.scalar("SELECT id FROM users WHERE email = :email", email=email),
    }


def start_trial(seeded: AuthEnv, actor: dict[str, Any]) -> None:
    response = seeded.client.post(
        "/api/v1/subscriptions", headers={**actor["headers"], "Idempotency-Key": _key()}, json={}
    )
    assert response.status_code == 200, response.json()


def reserve(seeded: AuthEnv, actor: dict[str, Any], key: str, **body: Any) -> Any:
    response = seeded.client.post(
        usage_path,
        headers={**actor["headers"], "Idempotency-Key": key},
        json=body or {},
    )
    assert response.status_code == 200, response.json()
    return response.json()["data"]


def current_quota(seeded: AuthEnv, actor: dict[str, Any]) -> dict[str, Any]:
    resolved = seeded.client.get(current, headers=actor["headers"])
    assert resolved.status_code == 200, resolved.json()
    quota = resolved.json()["data"]["quota"]
    assert len(quota) == 1
    return quota[0]


def month_start(offset_days: int = 0) -> datetime:
    now = datetime.now(UTC) + timedelta(days=offset_days)
    return service.month_window(now)[0]


def insert_usage(
    seeded: AuthEnv,
    actor: dict[str, Any],
    *,
    quantity: int,
    status: str,
    window_start: datetime,
    operation: str | None = None,
) -> None:
    seeded.execute(
        "INSERT INTO billing_usage_records "
        "(id, business_id, account_id, metric_code, operation_id, quantity, status, period_start) "
        "VALUES (:id, :business_id, :account_id, 'AI_REQUEST', :operation_id, "
        ":quantity, :status, :window)",
        id=uuid4(),
        business_id=UUID(actor["business_id"]),
        account_id=UUID(str(actor["user_id"])),
        operation_id=operation or f"seed-{uuid4().hex}",
        quantity=quantity,
        status=status,
        window=window_start,
    )


async def active_total(seeded: AuthEnv, actor: dict[str, Any]) -> int:
    async with seeded.session_factory() as db:
        value = await db.scalar(
            select(func.coalesce(func.sum(UsageRecord.quantity), 0)).where(
                UsageRecord.business_id == UUID(actor["business_id"]),
                UsageRecord.status.in_(("RESERVED", "COMMITTED")),
            )
        )
        return int(value or 0)


def test_reserve_duplicate_finish_and_authorization(
    seeded: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    actor = business(seeded, sent_emails)
    assert seeded.client.post(usage_path, json={}).status_code in {401, 422}
    denied = seeded.client.post(
        usage_path, headers={**actor["headers"], "Idempotency-Key": _key()}, json={}
    )
    assert denied.status_code == 200
    assert denied.json()["data"]["status"] == "REJECTED"
    assert denied.json()["data"]["reason"] == "NO_ACTIVE_SUBSCRIPTION"
    assert denied.json()["data"]["quota"] is None

    start_trial(seeded, actor)
    key = _key()
    first = reserve(seeded, actor, key)
    assert first["status"] == "RESERVED"
    assert first["reason"] == ""
    assert first["quota"] == {
        "metric_code": "AI_REQUEST",
        "used": 1,
        "limit": 50,
        "remaining": 49,
        "window_start": first["quota"]["window_start"],
        "window_end": first["quota"]["window_end"],
    }
    assert current_quota(seeded, actor)["used"] == 1
    assert current_quota(seeded, actor)["remaining"] == 49

    duplicate = reserve(seeded, actor, key)
    assert duplicate["status"] == "DUPLICATE"
    assert duplicate["reservation_id"] == first["reservation_id"]
    assert current_quota(seeded, actor)["used"] == 1

    changed_body = seeded.client.post(
        usage_path,
        headers={**actor["headers"], "Idempotency-Key": key},
        json={"quantity": 2},
    )
    assert changed_body.status_code == 409
    assert changed_body.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"
    assert current_quota(seeded, actor)["used"] == 1

    finish_path = f"{usage_path}/{first['reservation_id']}/finish"
    committed = seeded.client.post(
        finish_path, headers=actor["headers"], json={"outcome": "COMMITTED"}
    )
    assert committed.status_code == 200
    assert committed.json()["data"] == {
        "reservation_id": first["reservation_id"],
        "status": "COMMITTED",
        "recorded": True,
    }
    replay = seeded.client.post(
        finish_path, headers=actor["headers"], json={"outcome": "COMMITTED"}
    )
    assert replay.status_code == 200
    mismatch = seeded.client.post(finish_path, headers=actor["headers"], json={"outcome": "FAILED"})
    assert mismatch.status_code == 409
    assert mismatch.json()["error"]["code"] == "EXECUTION_CONFLICT"
    unknown = seeded.client.post(
        f"{usage_path}/{uuid4()}/finish", headers=actor["headers"], json={"outcome": "FAILED"}
    )
    assert unknown.status_code == 404

    invalid = seeded.client.post(
        usage_path,
        headers={**actor["headers"], "Idempotency-Key": _key()},
        json={"quantity": 0},
    )
    assert invalid.status_code == 422


def test_quota_exhaustion_and_monthly_reset_window(
    seeded: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    actor = business(seeded, sent_emails)
    start_trial(seeded, actor)
    insert_usage(seeded, actor, quantity=50, status="COMMITTED", window_start=month_start())
    assert current_quota(seeded, actor) == {
        "metric_code": "AI_REQUEST",
        "used": 50,
        "limit": 50,
        "remaining": 0,
        "window_start": current_quota(seeded, actor)["window_start"],
        "window_end": current_quota(seeded, actor)["window_end"],
    }
    exhausted = reserve(seeded, actor, _key())
    assert exhausted["status"] == "REJECTED"
    assert exhausted["reason"] == "QUOTA_EXHAUSTED"
    assert exhausted["quota"]["used"] == 50
    assert exhausted["quota"]["remaining"] == 0
    assert (
        seeded.scalar(
            "SELECT count(*) FROM billing_usage_records WHERE business_id = :business_id",
            business_id=UUID(actor["business_id"]),
        )
        == 1
    )

    other = business(seeded, sent_emails)
    start_trial(seeded, other)
    insert_usage(seeded, other, quantity=50, status="COMMITTED", window_start=month_start(-35))
    fresh = reserve(seeded, other, _key())
    assert fresh["status"] == "RESERVED"
    assert fresh["quota"]["used"] == 1
    assert current_quota(seeded, other)["used"] == 1
    assert current_quota(seeded, actor)["used"] == 50


def test_usage_isolation_and_cross_business_finish(
    seeded: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    first = business(seeded, sent_emails)
    second = business(seeded, sent_emails)
    start_trial(seeded, first)
    start_trial(seeded, second)
    booked = reserve(seeded, first, _key())
    assert booked["status"] == "RESERVED"
    assert current_quota(seeded, second)["used"] == 0
    cross = seeded.client.post(
        f"{usage_path}/{booked['reservation_id']}/finish",
        headers=second["headers"],
        json={"outcome": "FAILED"},
    )
    assert cross.status_code == 404
    assert (
        seeded.scalar(
            "SELECT status FROM billing_usage_records WHERE id = :reservation_id",
            reservation_id=UUID(booked["reservation_id"]),
        )
        == "RESERVED"
    )


async def prepare_single_quota_business(seeded: AuthEnv, actor: dict[str, Any]) -> None:
    plan_id = uuid4()
    plan = initial_plans(datetime.now(UTC))[1].model_copy(
        update={
            "plan_id": plan_id,
            "code": "LIMIT_ONE",
            "name": "Limit One",
            "description": "One request per month",
            "entitlements": [
                PlanEntitlement(
                    feature_code="ai.run",
                    metric_code="AI_REQUEST",
                    enabled=True,
                    quota_limit="1",
                    reset_policy="MONTHLY",
                )
            ],
        }
    )
    now = datetime.now(UTC)
    async with seeded.session_factory.begin() as db:
        db.add(
            PlanRecord(
                plan_id=plan_id,
                version=1,
                recorded_at=now,
                effective_at=now,
                reason="Limit one catalog entry",
                request_id="usage-concurrency-test",
                snapshot=plan.model_dump(mode="json"),
            )
        )
        db.add(
            SubscriptionRecord(
                business_id=UUID(actor["business_id"]),
                plan_id=plan_id,
                plan_version=1,
                status="ACTIVE",
                version=1,
                period_start=now - timedelta(days=1),
                period_end=now + timedelta(days=30),
                reason="Limit one subscription",
                request_id="usage-concurrency-test",
            )
        )


async def test_parallel_service_reserves_grant_exactly_one(
    seeded: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    actor = business(seeded, sent_emails)
    await prepare_single_quota_business(seeded, actor)
    operations = [
        UsageOperation(
            UUID(actor["business_id"]),
            UUID(str(actor["user_id"])),
            f"parallel:{uuid4().hex}",
            "usage-concurrency-test",
        )
        for _ in range(8)
    ]
    outcomes = await asyncio.gather(
        *(service.reserve_operation(seeded.session_factory, operation) for operation in operations)
    )
    statuses = [outcome.reservation.status for outcome in outcomes]
    assert statuses.count("RESERVED") == 1
    assert statuses.count("REJECTED") == 7
    rejected = next(o for o in outcomes if o.reservation.status == "REJECTED")
    assert rejected.reason == "QUOTA_EXHAUSTED"
    assert rejected.quota is not None
    assert rejected.quota.used == 1
    assert rejected.quota.limit == 1
    assert rejected.quota.remaining == 0
    assert await active_total(seeded, actor) == 1


def test_parallel_http_retries_count_once(
    seeded: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    actor = business(seeded, sent_emails)
    asyncio.run(prepare_single_quota_business(seeded, actor))
    key = _key()

    def send(_: int) -> Any:
        return seeded.client.post(
            usage_path,
            headers={**actor["headers"], "Idempotency-Key": key},
            json={},
        )

    with ThreadPoolExecutor(4) as pool:
        responses = list(pool.map(send, range(4)))
    payloads = [response.json()["data"] for response in responses]
    statuses = [payload["status"] for payload in payloads]
    assert statuses.count("RESERVED") == 1
    assert statuses.count("DUPLICATE") == 3
    assert len({payload["reservation_id"] for payload in payloads}) == 1
    assert asyncio.run(active_total(seeded, actor)) == 1

    finish_path = f"{usage_path}/{payloads[0]['reservation_id']}/finish"
    assert (
        seeded.client.post(
            finish_path, headers=actor["headers"], json={"outcome": "FAILED"}
        ).status_code
        == 200
    )
    assert (
        seeded.client.post(
            usage_path, headers={**actor["headers"], "Idempotency-Key": key}, json={}
        ).json()["data"]["status"]
        == "DUPLICATE"
    )


def test_cancel_keeps_rights_until_period_end(
    seeded: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    actor = business(seeded, sent_emails)
    start_trial(seeded, actor)
    business_id = UUID(actor["business_id"])
    subscription_id = seeded.scalar(
        "SELECT id FROM billing_subscriptions WHERE business_id = :business_id",
        business_id=actor["business_id"],
    )
    canceled = asyncio.run(
        service.cancel_subscription(seeded.session_factory, business_id, subscription_id, 1)
    )
    assert canceled.status == "CANCELED"
    booked = reserve(seeded, actor, _key())
    assert booked["status"] == "RESERVED"
    assert booked["quota"]["limit"] == 50
    seeded.execute(
        "UPDATE billing_subscriptions "
        "SET period_start = now() - interval '2 hours', period_end = now() - interval '1 hour' "
        "WHERE business_id = :business_id",
        business_id=business_id,
    )
    ended = reserve(seeded, actor, _key())
    assert ended["status"] == "REJECTED"
    assert ended["reason"] == "NO_ACTIVE_SUBSCRIPTION"
