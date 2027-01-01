import asyncio
import hashlib
import hmac
import json
import os
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from main import create_app
from oxii.api.billing_router import router as billing_router
from oxii.api.payments_router import router as payments_router
from oxii.core.config import reset_settings_cache
from oxii.core.dependencies import get_session_factory
from oxii.modules.billing.seed import seed_plans
from tests.integration.test_auth_lifecycle import (
    AuthEnv,
    _bearer,
    _key,
    _register_verified,
    sent_emails,
)

__all__ = ["sent_emails"]
pytestmark = pytest.mark.integration

WEBHOOK_SECRET = "integration-webhook-secret-0123456789abcdef"
SCHEMA_PREFIX = "test_billing_pay_"
STARTER_ID = "30000000-0000-4000-8000-000000000002"


@pytest.fixture
def pay_env(monkeypatch: pytest.MonkeyPatch) -> Iterator[AuthEnv]:
    monkeypatch.setenv("PAYMENTS_WEBHOOK_SECRET", WEBHOOK_SECRET)
    reset_settings_cache()
    direct = sa.engine.make_url(os.environ["DATABASE_DIRECT_URL"])
    schema = f"{SCHEMA_PREFIX}{uuid4().hex}"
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
    app.include_router(billing_router, prefix="/api/v1")
    app.include_router(payments_router, prefix="/api/v1")
    app.dependency_overrides[get_session_factory] = lambda: session_factory
    try:
        with TestClient(app, raise_server_exceptions=False) as client:
            yield AuthEnv(client=client, engine=probe, session_factory=session_factory)
    finally:
        probe.dispose()
        with admin.begin() as connection:
            connection.execute(sa.text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        admin.dispose()
        asyncio.run(app_engine.dispose())
        reset_settings_cache()


@pytest.fixture
def seeded(pay_env: AuthEnv) -> AuthEnv:
    asyncio.run(seed_plans(pay_env.session_factory))
    return pay_env


def make_business(env: AuthEnv, emails: list[dict[str, str]]) -> dict[str, Any]:
    _email, token, _ = _register_verified(env, emails)
    headers = _bearer(token)
    provision = env.client.post(
        "/api/v1/business",
        headers={**headers, "Idempotency-Key": _key()},
        json={"business_name": f"Toko {uuid4().hex}"},
    )
    assert provision.status_code == 200, provision.json()
    return {"headers": headers, "business_id": provision.json()["data"]["business_id"]}


def start_trial(actor: dict[str, Any], env: AuthEnv) -> Any:
    response = env.client.post(
        "/api/v1/subscriptions",
        headers={**actor["headers"], "Idempotency-Key": str(uuid4())},
        json={},
    )
    assert response.status_code == 200, response.json()
    return response.json()["data"]


def change_plan(actor: dict[str, Any], env: AuthEnv, expected_version: int) -> Any:
    response = env.client.post(
        "/api/v1/subscriptions",
        headers={**actor["headers"], "Idempotency-Key": str(uuid4())},
        json={
            "action": "CHANGE_PLAN",
            "confirm": True,
            "expected_version": expected_version,
            "plan_id": STARTER_ID,
            "plan_version": 1,
        },
    )
    assert response.status_code == 200, response.json()
    return response.json()["data"]


def checkout(env: AuthEnv, actor: dict[str, Any], subscription_id: str, key: str) -> Any:
    return env.client.post(
        "/api/v1/payments/checkout",
        headers={**actor["headers"], "Idempotency-Key": key},
        json={"subscription_id": subscription_id},
    )


def webhook_sign(body: bytes, timestamp: int, secret: str = WEBHOOK_SECRET) -> str:
    digest = hmac.new(secret.encode(), f"{timestamp}.".encode() + body, hashlib.sha256).hexdigest()
    return f"t={timestamp},v1={digest}"


def webhook(
    env: AuthEnv,
    payload: dict[str, Any],
    *,
    secret: str = WEBHOOK_SECRET,
    timestamp: int | None = None,
    raw: bytes | None = None,
) -> Any:
    body = raw if raw is not None else json.dumps(payload).encode()
    ts = timestamp if timestamp is not None else int(datetime.now(UTC).timestamp())
    return env.client.post(
        "/api/v1/payments/webhook",
        content=body,
        headers={
            "content-type": "application/json",
            "x-payment-signature": webhook_sign(body, ts, secret),
        },
    )


def webhook_payload(invoice: dict[str, Any], **overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "provider": invoice["provider"],
        "event_id": f"evt-{uuid4().hex}",
        "type": "payment.succeeded",
        "invoice_id": invoice["provider_invoice_id"],
        "payment_id": f"pay-{uuid4().hex}",
        "amount": invoice["amount"],
        "currency": "IDR",
        "period_start": invoice["period_start"],
        "timestamp": int(datetime.now(UTC).timestamp()),
    }
    payload.update(overrides)
    return payload


def test_billing_quota_requests_and_limits(
    seeded: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    actor = make_business(seeded, sent_emails)
    start_trial(actor, seeded)

    quota = seeded.client.get("/api/v1/billing/quota", headers=actor["headers"])
    assert quota.status_code == 200, quota.json()
    data = quota.json()["data"]
    assert data["subscription"]["status"] == "TRIALING"
    assert data["plan"]["code"] == "TRIAL"
    assert len(data["quota"]) == 1
    assert data["quota"][0]["metric_code"] == "AI_REQUEST"
    assert data["quota"][0]["used"] == 0
    assert data["quota"][0]["limit"] == 50
    assert data["quota"][0]["remaining"] == 50

    request = seeded.client.post(
        "/api/v1/billing/requests", headers={**actor["headers"], "Idempotency-Key": _key()}, json={}
    )
    assert request.status_code == 200, request.json()
    assert request.json()["data"]["status"] == "calculated"
    assert request.json()["data"]["quota"][0]["remaining"] == 50

    allowed = seeded.client.post(
        "/api/v1/billing/limits",
        headers={**actor["headers"], "Idempotency-Key": _key()},
        json={"metric_code": "AI_REQUEST", "quantity": 10},
    )
    assert allowed.status_code == 200, allowed.json()
    assert allowed.json()["data"]["decision"] == "ALLOWED"

    reserve = seeded.client.post(
        "/api/v1/usage",
        headers={**actor["headers"], "Idempotency-Key": f"op-{uuid4().hex}"},
        json={"metric_code": "AI_REQUEST", "quantity": 45},
    )
    assert reserve.status_code == 200, reserve.json()
    assert reserve.json()["data"]["status"] == "RESERVED"

    exhausted = seeded.client.post(
        "/api/v1/billing/limits",
        headers={**actor["headers"], "Idempotency-Key": _key()},
        json={"metric_code": "AI_REQUEST", "quantity": 10},
    )
    assert exhausted.status_code == 200, exhausted.json()
    decision = exhausted.json()["data"]
    assert decision["decision"] == "REJECTED"
    assert decision["reason"] == "QUOTA_EXHAUSTED"
    assert decision["quota"]["used"] == 45
    assert decision["quota"]["remaining"] == 5
    assert {offer["plan"]["code"] for offer in decision["plans"]} == {
        "TRIAL",
        "STARTER",
        "PROFESSIONAL",
        "BUSINESS",
    }

    anonymous = seeded.client.get("/api/v1/billing/quota")
    assert anonymous.status_code == 401
    missing_key = seeded.client.post(
        "/api/v1/billing/limits", headers=actor["headers"], json={"quantity": 1}
    )
    assert missing_key.status_code == 422


def test_billing_quota_is_tenant_scoped(seeded: AuthEnv, sent_emails: list[dict[str, str]]) -> None:
    first = make_business(seeded, sent_emails)
    second = make_business(seeded, sent_emails)
    start_trial(first, seeded)
    quota = seeded.client.get("/api/v1/billing/quota", headers=second["headers"])
    assert quota.status_code == 200, quota.json()
    data = quota.json()["data"]
    assert data["subscription"] is None
    assert data["quota"] == []
    limits = seeded.client.post(
        "/api/v1/billing/limits",
        headers={**second["headers"], "Idempotency-Key": _key()},
        json={"quantity": 1},
    )
    assert limits.status_code == 200
    assert limits.json()["data"]["decision"] == "REJECTED"
    assert limits.json()["data"]["reason"] == "NO_ACTIVE_SUBSCRIPTION"
    assert first["business_id"] != second["business_id"]


def test_checkout_webhook_activation_and_idempotency(
    seeded: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    actor = make_business(seeded, sent_emails)
    trial = start_trial(actor, seeded)
    changed = change_plan(actor, seeded, expected_version=1)
    pending = changed["subscription"]
    assert pending["status"] == "PENDING_PAYMENT"
    assert pending["plan_id"] == STARTER_ID

    key = str(uuid4())
    created = checkout(seeded, actor, str(pending["subscription_id"]), key)
    assert created.status_code == 200, created.json()
    invoice = created.json()["data"]["invoice"]
    assert invoice["status"] == "OPEN"
    assert invoice["amount"] == "100000"
    assert invoice["currency"] == "IDR"
    assert created.json()["data"]["checkout"]["status"] == "PENDING"
    assert (
        created.json()["data"]["checkout"]["provider_invoice_id"] == invoice["provider_invoice_id"]
    )

    replay = checkout(seeded, actor, str(pending["subscription_id"]), key)
    assert replay.status_code == 200
    assert replay.json()["data"]["invoice"]["invoice_id"] == invoice["invoice_id"]

    other_key = checkout(seeded, actor, str(pending["subscription_id"]), str(uuid4()))
    assert other_key.status_code == 200
    assert other_key.json()["data"]["invoice"]["invoice_id"] == invoice["invoice_id"]
    assert (
        seeded.scalar(
            "SELECT count(*) FROM billing_invoices WHERE subscription_id = :sid",
            sid=pending["subscription_id"],
        )
        == 1
    )

    conflict = checkout(seeded, actor, str(uuid4()), key)
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"

    wrong_status = checkout(
        seeded, actor, str(trial["subscription"]["subscription_id"]), str(uuid4())
    )
    assert wrong_status.status_code == 409

    missing = seeded.client.post(
        "/api/v1/payments/webhook", content=b"{}", headers={"content-type": "application/json"}
    )
    assert missing.status_code == 401
    forged = webhook(seeded, webhook_payload(invoice), secret="wrong-secret-0123456789abcdef")
    assert forged.status_code == 401
    assert forged.json()["error"]["code"] == "INVALID_SIGNATURE"

    payload = webhook_payload(invoice)
    applied = webhook(seeded, payload)
    assert applied.status_code == 200, applied.json()
    assert applied.json()["data"]["status"] == "applied"

    current = seeded.client.get("/api/v1/subscriptions/current", headers=actor["headers"])
    assert current.status_code == 200, current.json()
    assert current.json()["data"]["subscription"]["status"] == "ACTIVE"

    detail = seeded.client.get(
        f"/api/v1/payments/invoices/{invoice['invoice_id']}", headers=actor["headers"]
    )
    assert detail.status_code == 200, detail.json()
    assert detail.json()["data"]["status"] == "PAID"
    assert detail.json()["data"]["paid_at"] is not None
    payments = detail.json()["data"]["payments"]
    assert len(payments) == 1
    assert payments[0]["status"] == "VERIFIED"
    assert payments[0]["amount"] == "100000"

    duplicate = webhook(seeded, payload)
    assert duplicate.status_code == 200
    assert duplicate.json()["data"]["status"] == "duplicate"
    assert seeded.scalar("SELECT count(*) FROM billing_payments") == 1
    assert seeded.scalar("SELECT count(*) FROM billing_webhook_events") == 1

    tampered = webhook_payload(invoice, amount="1", payment_id=f"pay-{uuid4().hex}")
    rejected = webhook(seeded, tampered)
    assert rejected.status_code == 422
    assert rejected.json()["error"]["code"] == "PAYMENT_VERIFICATION_FAILED"
    assert seeded.scalar("SELECT count(*) FROM billing_payments") == 1

    unknown = webhook_payload(
        invoice, invoice_id="sandbox-does-not-exist", payment_id=f"pay-{uuid4().hex}"
    )
    ignored = webhook(seeded, unknown)
    assert ignored.status_code == 200
    assert ignored.json()["data"]["status"] == "ignored"

    listed = seeded.client.get("/api/v1/payments", headers=actor["headers"])
    assert listed.status_code == 200
    assert len(listed.json()["data"]["items"]) == 1
    invoices = seeded.client.get("/api/v1/payments/invoices", headers=actor["headers"])
    assert invoices.status_code == 200
    assert [item["invoice_id"] for item in invoices.json()["data"]["items"]] == [
        invoice["invoice_id"]
    ]


def test_late_callback_records_payment_once_and_does_not_reactivate(
    seeded: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    actor = make_business(seeded, sent_emails)
    start_trial(actor, seeded)
    changed = change_plan(actor, seeded, expected_version=1)
    pending = changed["subscription"]
    created = checkout(seeded, actor, str(pending["subscription_id"]), str(uuid4()))
    invoice = created.json()["data"]["invoice"]

    past_end = (datetime.now(UTC) - timedelta(days=1)).isoformat().replace("+00:00", "Z")
    past_start = (datetime.now(UTC) - timedelta(days=2)).isoformat().replace("+00:00", "Z")
    seeded.execute(
        "UPDATE billing_subscriptions SET period_start = :start, period_end = :end WHERE id = :sid",
        start=past_start,
        end=past_end,
        sid=pending["subscription_id"],
    )

    payload = webhook_payload(invoice)
    first = webhook(seeded, payload)
    assert first.status_code == 200, first.json()
    assert first.json()["data"]["status"] == "ignored"
    assert seeded.scalar("SELECT count(*) FROM billing_payments") == 1
    assert seeded.scalar("SELECT status FROM billing_payments") == "VERIFIED"
    assert (
        seeded.scalar(
            "SELECT status FROM billing_invoices WHERE id = :iid", iid=invoice["invoice_id"]
        )
        == "PAID"
    )

    current = seeded.client.get("/api/v1/subscriptions/current", headers=actor["headers"])
    assert current.status_code == 200
    assert current.json()["data"]["subscription"]["status"] == "EXPIRED"
    assert current.json()["data"]["quota"] == []

    repeat = webhook(seeded, payload)
    assert repeat.status_code == 200
    assert repeat.json()["data"]["status"] == "duplicate"
    assert seeded.scalar("SELECT count(*) FROM billing_payments") == 1
    assert seeded.scalar("SELECT count(*) FROM billing_webhook_events") == 1


def test_failed_payment_webhook_is_recorded_once(
    seeded: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    actor = make_business(seeded, sent_emails)
    start_trial(actor, seeded)
    changed = change_plan(actor, seeded, expected_version=1)
    pending = changed["subscription"]
    created = checkout(seeded, actor, str(pending["subscription_id"]), str(uuid4()))
    invoice = created.json()["data"]["invoice"]

    payload = webhook_payload(invoice, type="payment.failed")
    first = webhook(seeded, payload)
    assert first.status_code == 200, first.json()
    assert seeded.scalar("SELECT count(*) FROM billing_payments") == 1
    assert seeded.scalar("SELECT status FROM billing_payments") == "REJECTED"
    assert (
        seeded.scalar(
            "SELECT status FROM billing_subscriptions WHERE id = :sid",
            sid=pending["subscription_id"],
        )
        == "PENDING_PAYMENT"
    )

    repeat = webhook(seeded, payload)
    assert repeat.json()["data"]["status"] == "duplicate"
    assert seeded.scalar("SELECT count(*) FROM billing_payments") == 1


def test_payments_are_tenant_scoped(seeded: AuthEnv, sent_emails: list[dict[str, str]]) -> None:
    first = make_business(seeded, sent_emails)
    second = make_business(seeded, sent_emails)
    start_trial(first, seeded)
    changed = change_plan(first, seeded, expected_version=1)
    pending = changed["subscription"]
    created = checkout(seeded, first, str(pending["subscription_id"]), str(uuid4()))
    invoice = created.json()["data"]["invoice"]

    foreign = seeded.client.get(
        f"/api/v1/payments/invoices/{invoice['invoice_id']}", headers=second["headers"]
    )
    assert foreign.status_code == 404
    foreign_checkout = checkout(seeded, second, str(pending["subscription_id"]), str(uuid4()))
    assert foreign_checkout.status_code == 404
    foreign_invoices = seeded.client.get("/api/v1/payments/invoices", headers=second["headers"])
    assert foreign_invoices.status_code == 200
    assert foreign_invoices.json()["data"]["items"] == []
    foreign_payments = seeded.client.get("/api/v1/payments", headers=second["headers"])
    assert foreign_payments.json()["data"]["items"] == []

    anonymous = seeded.client.get("/api/v1/payments/invoices")
    assert anonymous.status_code == 401
    anonymous_checkout = seeded.client.post(
        "/api/v1/payments/checkout",
        headers={"Idempotency-Key": str(uuid4())},
        json={"subscription_id": str(pending["subscription_id"])},
    )
    assert anonymous_checkout.status_code == 401


def test_paid_invoice_ignores_late_and_duplicate_signed_events(
    seeded: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    actor = make_business(seeded, sent_emails)
    start_trial(actor, seeded)
    changed = change_plan(actor, seeded, expected_version=1)
    pending = changed["subscription"]
    created = checkout(seeded, actor, str(pending["subscription_id"]), str(uuid4()))
    assert created.status_code == 200, created.json()
    invoice = created.json()["data"]["invoice"]

    applied = webhook(seeded, webhook_payload(invoice))
    assert applied.status_code == 200, applied.json()
    assert applied.json()["data"]["status"] == "applied"
    assert seeded.scalar("SELECT count(*) FROM billing_payments") == 1
    current = seeded.client.get("/api/v1/subscriptions/current", headers=actor["headers"])
    assert current.json()["data"]["subscription"]["status"] == "ACTIVE"

    late_success = webhook(
        seeded,
        webhook_payload(invoice, event_id=f"evt-{uuid4().hex}", payment_id=f"pay-{uuid4().hex}"),
    )
    assert late_success.status_code == 200, late_success.json()
    assert late_success.json()["data"]["status"] == "duplicate"
    assert seeded.scalar("SELECT count(*) FROM billing_payments") == 1

    late_failure = webhook(
        seeded,
        webhook_payload(
            invoice,
            type="payment.failed",
            event_id=f"evt-{uuid4().hex}",
            payment_id=f"pay-{uuid4().hex}",
        ),
    )
    assert late_failure.status_code == 200, late_failure.json()
    assert late_failure.json()["data"]["status"] == "duplicate"
    assert seeded.scalar("SELECT count(*) FROM billing_payments") == 1
    assert (
        seeded.scalar(
            "SELECT status FROM billing_subscriptions WHERE id = :sid",
            sid=pending["subscription_id"],
        )
        == "ACTIVE"
    )
    assert (
        seeded.scalar(
            "SELECT status FROM billing_invoices WHERE id = :iid", iid=invoice["invoice_id"]
        )
        == "PAID"
    )
    detail = seeded.client.get(
        f"/api/v1/payments/invoices/{invoice['invoice_id']}", headers=actor["headers"]
    )
    assert detail.status_code == 200
    assert len(detail.json()["data"]["payments"]) == 1
