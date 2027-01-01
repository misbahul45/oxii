from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, datetime, timedelta

import pytest

from oxii.modules.billing.seed import seed_plans
from tests.integration.support_case import (
    AuthEnv,
    auth_env,
    bearer,
    headers,
    key,
    make_admin,
    make_second_admin,
    open_ticket,
    register_user,
    sent_emails,
)

__all__ = ["auth_env", "sent_emails"]

pytestmark = pytest.mark.integration


def _future(hours: int = 1) -> str:
    return (datetime.now(UTC) + timedelta(hours=hours)).isoformat()


def _setup_ticket_with_request(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> tuple[str, str, str, str]:
    _email, token, _session = register_user(auth_env, sent_emails)
    opened = open_ticket(
        auth_env.client,
        token,
        incident=f"INC-{uuid.uuid4().hex[:6].upper()}",
        support_access_reason="Mohon admin memeriksa pesanan",
    )
    assert opened.status_code == 200, opened.text
    ticket_id = opened.json()["data"]["ticket_id"]
    grant_id = auth_env.scalar(
        "SELECT id FROM support_grants WHERE status = 'requested' ORDER BY created_at DESC LIMIT 1"
    )
    request_id = auth_env.scalar(
        "SELECT request_id FROM support_grants WHERE id = :id", id=grant_id
    )
    return token, ticket_id, str(grant_id), str(request_id)


def test_review_requires_admin_and_owner_approval(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    token, _ticket, grant_id, _request = _setup_ticket_with_request(auth_env, sent_emails)
    admin = make_admin(auth_env, "review-admin@example.test")

    user_review = auth_env.client.post(
        "/api/v1/admin/requests",
        json={"grant_id": grant_id, "reason": "uji", "expires_at": _future()},
        headers=headers(bearer(token), key=key()),
    )
    assert user_review.status_code == 403

    missing = auth_env.client.post(
        "/api/v1/admin/requests",
        json={"grant_id": str(uuid.uuid4()), "reason": "uji", "expires_at": _future()},
        headers=headers(admin, key=key()),
    )
    assert missing.status_code == 404

    admin_created = auth_env.client.post(
        "/api/v1/admin/requests/new",
        json={
            "tenant_id": str(
                auth_env.scalar("SELECT tenant_id FROM support_grants WHERE id = :id", id=grant_id)
            ),
            "subject_user_id": str(
                auth_env.scalar(
                    "SELECT subject_user_id FROM support_grants WHERE id = :id", id=grant_id
                )
            ),
            "ticket_id": _ticket,
            "reason": "Permintaan tanpa persetujuan pemilik",
        },
        headers=headers(admin, key=key()),
    )
    assert admin_created.status_code == 200, admin_created.text
    no_approval_grant = admin_created.json()["data"]["grant_id"]
    assert admin_created.json()["data"]["owner_approved"] is False

    blocked = auth_env.client.post(
        "/api/v1/admin/requests",
        json={"grant_id": no_approval_grant, "reason": "Coba tinjau", "expires_at": _future()},
        headers=headers(admin, key=key()),
    )
    assert blocked.status_code == 409, blocked.text
    status = auth_env.scalar(
        "SELECT status FROM support_grants WHERE id = :id", id=no_approval_grant
    )
    assert status == "requested"
    assert (
        auth_env.scalar(
            "SELECT count(*) FROM administrative_actions WHERE target_id = :id",
            id=no_approval_grant,
        )
        == 0
    )

    past = auth_env.client.post(
        "/api/v1/admin/requests",
        json={
            "grant_id": grant_id,
            "reason": "uji",
            "expires_at": (datetime.now(UTC) - timedelta(hours=1)).isoformat(),
        },
        headers=headers(admin, key=key()),
    )
    assert past.status_code == 422


def test_review_positive_audit_reason_and_expiry_and_replay(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    _token, _ticket, grant_id, _request = _setup_ticket_with_request(auth_env, sent_emails)
    admin = make_admin(auth_env, "review2-admin@example.test")
    idem = key()
    expires = _future(2)
    response = auth_env.client.post(
        "/api/v1/admin/requests",
        json={
            "grant_id": grant_id,
            "reason": "Verifikasi pesanan pelanggan",
            "expires_at": expires,
        },
        headers=headers(admin, key=idem, request_id=str(uuid.uuid4())),
    )
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["status"] == "reviewed"
    assert data["grant_status"] == "granted"
    assert data["event"] == "administration.reviewed.v1"
    assert data["replayed"] is False

    replay = auth_env.client.post(
        "/api/v1/admin/requests",
        json={
            "grant_id": grant_id,
            "reason": "Verifikasi pesanan pelanggan",
            "expires_at": expires,
        },
        headers=headers(admin, key=idem, request_id=str(uuid.uuid4())),
    )
    assert replay.status_code == 200
    assert replay.json()["data"]["replayed"] is True
    assert auth_env.scalar("SELECT count(*) FROM administrative_actions") == 1

    action = auth_env.rows(
        "SELECT action, target_type, reason, details FROM administrative_actions "
        "WHERE target_id = :id",
        id=grant_id,
    )
    assert len(action) == 1
    assert action[0]["action"] == "support_access_granted"
    assert action[0]["target_type"] == "support_grant"
    assert action[0]["reason"] == "Verifikasi pesanan pelanggan"
    assert action[0]["details"]["expires_at"].startswith(expires[:19])
    assert action[0]["details"]["event"] == "administration.reviewed.v1"

    audit = auth_env.rows(
        "SELECT action, metadata FROM audit_logs WHERE resource_type = 'support_grant' "
        "AND action = 'administration.reviewed'"
    )
    assert len(audit) == 1
    assert audit[0]["metadata"]["reason"] == "Verifikasi pesanan pelanggan"
    assert audit[0]["metadata"]["expires_at"].startswith(expires[:19])

    grant = auth_env.rows("SELECT * FROM support_grants WHERE id = :id", id=grant_id)[0]
    assert grant["status"] == "granted"
    assert grant["expires_at"] is not None
    assert grant["support_actor_id"] is not None

    listing = auth_env.client.get("/api/v1/admin/requests", headers=admin)
    assert listing.status_code == 200
    assert listing.json()["data"]["total"] >= 1

    active = auth_env.client.get("/api/v1/admin/support-grants", headers=admin)
    assert active.status_code == 200
    assert any(item["grant_id"] == grant_id for item in active.json()["data"]["items"])


def test_revoke_blocked_by_active_operator_session_then_succeeds(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    _token, _ticket, grant_id, request_id = _setup_ticket_with_request(auth_env, sent_emails)
    admin = make_admin(auth_env, "revoke-admin@example.test")
    auth_env.client.post(
        "/api/v1/admin/requests",
        json={"grant_id": grant_id, "reason": "Akses sementara", "expires_at": _future(2)},
        headers=headers(admin, key=key()),
    )
    second = make_second_admin(auth_env, "revoke-admin2@example.test")

    mismatch = auth_env.client.post(
        f"/api/v1/admin/support-grants/{grant_id}/revoke",
        json={"request_id": str(uuid.uuid4())},
        headers=headers(second, key=key()),
    )
    assert mismatch.status_code == 409

    blocked = auth_env.client.post(
        f"/api/v1/admin/support-grants/{grant_id}/revoke",
        json={"request_id": request_id},
        headers=headers(second, key=key()),
    )
    assert blocked.status_code == 409, blocked.text
    assert (
        auth_env.scalar("SELECT status FROM support_grants WHERE id = :id", id=grant_id)
        == "granted"
    )

    auth_env.execute(
        "UPDATE auth_sessions SET revoked_at = :now, revoked_reason = 'test' "
        "WHERE user_id = (SELECT support_actor_id FROM support_grants WHERE id = :id) "
        "AND revoked_at IS NULL",
        now=datetime.now(UTC),
        id=grant_id,
    )

    idem = key()
    revoked = auth_env.client.post(
        f"/api/v1/admin/support-grants/{grant_id}/revoke",
        json={"request_id": request_id},
        headers=headers(second, key=idem),
    )
    assert revoked.status_code == 200, revoked.text
    assert revoked.json()["data"]["status"] == "revoked"
    assert revoked.json()["data"]["event"] == "administration.support_access_revoked.v1"

    replay = auth_env.client.post(
        f"/api/v1/admin/support-grants/{grant_id}/revoke",
        json={"request_id": request_id},
        headers=headers(second, key=idem),
    )
    assert replay.status_code == 200
    assert replay.json()["data"]["replayed"] is True
    assert (
        auth_env.scalar(
            "SELECT count(*) FROM administrative_actions WHERE action = 'support_access_revoked'"
        )
        == 1
    )
    assert (
        auth_env.scalar(
            "SELECT count(*) FROM audit_logs WHERE action = 'administration.support_access_revoked'"
        )
        == 1
    )

    assert auth_env.client.get("/api/v1/admin/support-grants", headers=admin).status_code == 401
    after = auth_env.client.get("/api/v1/admin/support-grants", headers=second)
    assert after.status_code == 200
    assert all(item["status"] != "granted" for item in after.json()["data"]["items"])


def test_account_suspend_revokes_sessions_and_restore_logs(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    email, token, _session = register_user(auth_env, sent_emails)
    user_id = auth_env.scalar("SELECT id FROM users WHERE email = :email", email=email)
    admin = make_admin(auth_env, "acc-admin@example.test")

    listing = auth_env.client.get("/api/v1/admin/accounts", headers=admin)
    assert listing.status_code == 200
    items = listing.json()["data"]["items"]
    assert any(item["user_id"] == str(user_id) for item in items)
    assert all("password_hash" not in item for item in items)

    suspend = auth_env.client.post(
        f"/api/v1/admin/accounts/{user_id}/suspend",
        json={"reason": "Pelanggaran syarat layanan"},
        headers=headers(admin, key=key()),
    )
    assert suspend.status_code == 200, suspend.text
    data = suspend.json()["data"]
    assert data["status"] == "suspended"
    assert data["sessions_revoked"] >= 1
    assert data["event"] == "accounts.verified.v1"

    assert auth_env.client.get("/api/v1/auth/me", headers=bearer(token)).status_code == 401

    action = auth_env.rows(
        "SELECT action, details FROM administrative_actions WHERE target_id = :id", id=user_id
    )
    assert len(action) == 1
    assert action[0]["action"] == "account.suspended"
    assert action[0]["details"]["before"] == "active"
    assert action[0]["details"]["after"] == "suspended"

    already = auth_env.client.post(
        f"/api/v1/admin/accounts/{user_id}/suspend",
        json={"reason": "Lagi"},
        headers=headers(admin, key=key()),
    )
    assert already.status_code == 409

    restore = auth_env.client.post(
        f"/api/v1/admin/accounts/{user_id}/restore",
        json={"reason": "Pemulihan setelah peninjauan"},
        headers=headers(admin, key=key()),
    )
    assert restore.status_code == 200, restore.text
    assert restore.json()["data"]["status"] == "active"
    actions = auth_env.rows(
        "SELECT action, details FROM administrative_actions "
        "WHERE target_id = :id ORDER BY occurred_at",
        id=user_id,
    )
    assert [row["action"] for row in actions] == ["account.suspended", "account.restored"]
    assert actions[1]["details"]["before"] == "suspended"
    assert actions[1]["details"]["after"] == "active"


def test_admin_account_cannot_be_suspended(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    admin = make_admin(auth_env, "protect-admin@example.test")
    admin_id = auth_env.scalar("SELECT id FROM users WHERE email = 'protect-admin@example.test'")
    response = auth_env.client.post(
        f"/api/v1/admin/accounts/{admin_id}/suspend",
        json={"reason": "uji"},
        headers=headers(admin, key=key()),
    )
    assert response.status_code == 403


def test_adjustment_stores_reason_before_after_actor(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    _email, _token, _session = register_user(auth_env, sent_emails)
    tenant_id = auth_env.scalar("SELECT tenant_id FROM users WHERE email = :e", e=_email)
    asyncio.run(seed_plans(auth_env.session_factory))
    plan = auth_env.rows(
        "SELECT plan_id, version FROM billing_plan_revisions ORDER BY version DESC LIMIT 1"
    )[0]
    subscription_id = uuid.uuid4()
    now = datetime.now(UTC)
    auth_env.execute(
        "INSERT INTO billing_subscriptions "
        "(id, business_id, plan_id, plan_version, status, version, "
        "period_start, period_end, reason, request_id) "
        "VALUES (:id, :bid, :pid, :pv, 'ACTIVE', 1, :ps, :pe, 'seed', :rid)",
        id=subscription_id,
        bid=tenant_id,
        pid=plan["plan_id"],
        pv=plan["version"],
        ps=now,
        pe=now + timedelta(days=30),
        rid="seed-request",
    )
    admin = make_admin(auth_env, "adj-admin@example.test")

    wrong_before = auth_env.client.post(
        "/api/v1/admin/adjustments",
        json={
            "target_type": "subscription",
            "target_id": str(subscription_id),
            "field": "status",
            "expected_before": "CANCELED",
            "new_value": "PAST_DUE",
            "reason": "Koreksi status",
        },
        headers=headers(admin, key=key()),
    )
    assert wrong_before.status_code == 409
    assert (
        auth_env.scalar(
            "SELECT status FROM billing_subscriptions WHERE id = :id", id=subscription_id
        )
        == "ACTIVE"
    )

    invalid = auth_env.client.post(
        "/api/v1/admin/adjustments",
        json={
            "target_type": "subscription",
            "target_id": str(subscription_id),
            "field": "status",
            "expected_before": "ACTIVE",
            "new_value": "NOT_A_STATUS",
            "reason": "Koreksi",
        },
        headers=headers(admin, key=key()),
    )
    assert invalid.status_code == 422

    idem = key()
    ok = auth_env.client.post(
        "/api/v1/admin/adjustments",
        json={
            "target_type": "subscription",
            "target_id": str(subscription_id),
            "field": "status",
            "expected_before": "ACTIVE",
            "new_value": "PAST_DUE",
            "reason": "Koreksi siklus langganan",
        },
        headers=headers(admin, key=idem),
    )
    assert ok.status_code == 200, ok.text
    data = ok.json()["data"]
    assert data["before"] == "ACTIVE"
    assert data["after"] == "PAST_DUE"
    assert data["event"] == "adjustments.verified.v1"
    assert data["actor_user_id"] == str(
        auth_env.scalar("SELECT id FROM users WHERE email = 'adj-admin@example.test'")
    )
    assert (
        auth_env.scalar(
            "SELECT status FROM billing_subscriptions WHERE id = :id", id=subscription_id
        )
        == "PAST_DUE"
    )

    action = auth_env.rows(
        "SELECT * FROM administrative_actions WHERE action = 'subscription.adjusted'"
    )
    assert len(action) == 1
    assert action[0]["details"]["field"] == "status"
    assert action[0]["details"]["before"] == "ACTIVE"
    assert action[0]["details"]["after"] == "PAST_DUE"
    assert action[0]["reason"] == "Koreksi siklus langganan"

    replay = auth_env.client.post(
        "/api/v1/admin/adjustments",
        json={
            "target_type": "subscription",
            "target_id": str(subscription_id),
            "field": "status",
            "expected_before": "ACTIVE",
            "new_value": "PAST_DUE",
            "reason": "Koreksi siklus langganan",
        },
        headers=headers(admin, key=idem),
    )
    assert replay.status_code == 200
    assert replay.json()["data"]["replayed"] is True
    assert auth_env.scalar("SELECT count(*) FROM administrative_actions") == 1

    assert (
        auth_env.scalar(
            "SELECT version FROM billing_subscriptions WHERE id = :id", id=subscription_id
        )
        == 2
    )
    listing = auth_env.client.get("/api/v1/admin/adjustments", headers=admin)
    assert listing.status_code == 200
    assert listing.json()["data"]["total"] == 1

    actions = auth_env.client.get("/api/v1/admin/actions", headers=admin)
    assert actions.status_code == 200
    assert actions.json()["data"]["total"] == 1


def test_admin_routes_require_auth(auth_env: AuthEnv) -> None:
    assert auth_env.client.get("/api/v1/admin/requests").status_code == 401
    assert auth_env.client.get("/api/v1/admin/accounts").status_code == 401
    assert auth_env.client.get("/api/v1/admin/adjustments").status_code == 401
    assert auth_env.client.get("/api/v1/admin/actions").status_code == 401
    assert auth_env.client.get("/api/v1/admin/tickets").status_code == 401


def test_adjustment_validates_period_end_without_partial_change(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    _email, _token, _session = register_user(auth_env, sent_emails)
    tenant_id = auth_env.scalar("SELECT tenant_id FROM users WHERE email = :e", e=_email)
    asyncio.run(seed_plans(auth_env.session_factory))
    plan = auth_env.rows(
        "SELECT plan_id, version FROM billing_plan_revisions ORDER BY version DESC LIMIT 1"
    )[0]
    subscription_id = uuid.uuid4()
    now = datetime.now(UTC)
    auth_env.execute(
        "INSERT INTO billing_subscriptions "
        "(id, business_id, plan_id, plan_version, status, version, "
        "period_start, period_end, reason, request_id) "
        "VALUES (:id, :bid, :pid, :pv, 'ACTIVE', 1, :ps, :pe, 'seed', :rid)",
        id=subscription_id,
        bid=tenant_id,
        pid=plan["plan_id"],
        pv=plan["version"],
        ps=now,
        pe=now + timedelta(days=30),
        rid="seed-request",
    )
    admin = make_admin(auth_env, "adj2-admin@example.test")
    before = auth_env.scalar(
        "SELECT period_end FROM billing_subscriptions WHERE id = :id", id=subscription_id
    )
    expected_before = before.isoformat()

    naive = auth_env.client.post(
        "/api/v1/admin/adjustments",
        json={
            "target_type": "subscription",
            "target_id": str(subscription_id),
            "field": "period_end",
            "expected_before": expected_before,
            "new_value": "2030-01-01T00:00:00",
            "reason": "Koreksi tanpa zona waktu",
        },
        headers=headers(admin, key=key()),
    )
    assert naive.status_code == 422, naive.text

    inverted = auth_env.client.post(
        "/api/v1/admin/adjustments",
        json={
            "target_type": "subscription",
            "target_id": str(subscription_id),
            "field": "period_end",
            "expected_before": expected_before,
            "new_value": (now - timedelta(days=1)).isoformat(),
            "reason": "period_end sebelum period_start",
        },
        headers=headers(admin, key=key()),
    )
    assert inverted.status_code in {409, 422}, inverted.text
    assert (
        auth_env.scalar(
            "SELECT period_end FROM billing_subscriptions WHERE id = :id", id=subscription_id
        )
        == before
    )
    assert auth_env.scalar("SELECT count(*) FROM administrative_actions") == 0

    ok = auth_env.client.post(
        "/api/v1/admin/adjustments",
        json={
            "target_type": "subscription",
            "target_id": str(subscription_id),
            "field": "period_end",
            "expected_before": expected_before,
            "new_value": (now + timedelta(days=60)).isoformat(),
            "reason": "Perpanjangan periode langganan",
        },
        headers=headers(admin, key=key()),
    )
    assert ok.status_code == 200, ok.text
    assert ok.json()["data"]["field"] == "period_end"
    assert ok.json()["data"]["before"] == expected_before
    actions = auth_env.rows(
        "SELECT * FROM administrative_actions WHERE action = 'subscription.adjusted'"
    )
    assert len(actions) == 1
    assert actions[0]["details"]["field"] == "period_end"
