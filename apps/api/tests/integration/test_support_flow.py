from __future__ import annotations

import uuid

import pytest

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

OPEN_PATH = "/api/v1/support/requests"


def _open_body(incident: str, **overrides: object) -> dict[str, object]:
    body: dict[str, object] = {
        "incident_code": incident,
        "category": "other",
        "subject": "Pesanan terlambat",
        "description": "Pesanan saya belum sampai",
    }
    body.update(overrides)
    return body


def test_open_ticket_requires_auth(auth_env: AuthEnv) -> None:
    response = auth_env.client.post(
        OPEN_PATH, json=_open_body("INC-1001"), headers={"Idempotency-Key": key()}
    )
    assert response.status_code == 401
    assert auth_env.scalar("SELECT count(*) FROM support_requests") == 0


def test_open_ticket_positive_and_replay(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    _email, token, _session = register_user(auth_env, sent_emails)
    idem = key()
    response = open_ticket(auth_env.client, token, incident="INC-2001", key=idem)
    assert response.status_code == 200, response.text
    payload = response.json()
    data = payload["data"]
    assert payload["request_id"] == response.headers["x-request-id"]
    assert data["status"] == "open"
    assert data["tracking_number"].startswith("TKT-")
    assert data["incident_code"] == "INC-2001"
    assert data["event"] == "support.open.v1"
    assert data["replayed"] is False
    assert response.headers["cache-control"] == "no-store"
    ticket_id = data["ticket_id"]

    replay = auth_env.client.post(
        OPEN_PATH, json=_open_body("INC-2001"), headers=headers(bearer(token), key=idem)
    )
    assert replay.status_code == 200
    assert replay.json()["data"]["replayed"] is True
    assert replay.json()["data"]["ticket_id"] == ticket_id
    assert auth_env.scalar("SELECT count(*) FROM support_requests") == 1
    assert auth_env.scalar("SELECT count(*) FROM support_idempotency_records") == 1

    conflict = auth_env.client.post(
        OPEN_PATH,
        json=_open_body("INC-2001", subject="Berubah"),
        headers=headers(bearer(token), key=idem),
    )
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"
    assert auth_env.scalar("SELECT count(*) FROM support_requests") == 1

    duplicate = open_ticket(auth_env.client, token, incident="INC-2001")
    assert duplicate.status_code == 409
    assert auth_env.scalar("SELECT count(*) FROM support_requests") == 1

    audit = auth_env.rows(
        "SELECT action, resource_type, metadata FROM audit_logs "
        "WHERE resource_type='support_request'"
    )
    assert len(audit) == 1
    assert audit[0]["action"] == "support.opened"
    assert audit[0]["metadata"]["event"] == "support.open.v1"
    assert "description" not in audit[0]["metadata"]


def test_open_ticket_rejects_secret_attachment_without_partial_effect(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    _email, token, _session = register_user(auth_env, sent_emails)
    response = open_ticket(
        auth_env.client,
        token,
        incident="INC-3001",
        attachments=[{"name": "catatan.txt", "content": "password = hunter2secret"}],
    )
    assert response.status_code == 422, response.text
    assert auth_env.scalar("SELECT count(*) FROM support_requests") == 0
    assert auth_env.scalar("SELECT count(*) FROM support_idempotency_records") == 0
    assert (
        auth_env.scalar("SELECT count(*) FROM audit_logs WHERE resource_type='support_request'")
        == 0
    )

    secret_in_body = open_ticket(
        auth_env.client,
        token,
        incident="INC-3002",
        description="token: abcdef12345678901234",
    )
    assert secret_in_body.status_code == 422
    assert auth_env.scalar("SELECT count(*) FROM support_requests") == 0


def test_admin_cannot_use_user_support_routes(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    admin = make_admin(auth_env, "support-admin@example.test")
    response = auth_env.client.post(
        OPEN_PATH, json=_open_body("INC-4001"), headers=headers(admin, key=key())
    )
    assert response.status_code == 403
    assert auth_env.scalar("SELECT count(*) FROM support_requests") == 0


def test_user_list_and_detail_isolation(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    _e1, token1, _s1 = register_user(auth_env, sent_emails)
    _e2, token2, _s2 = register_user(auth_env, sent_emails)
    first = open_ticket(auth_env.client, token1, incident="INC-5001")
    assert first.status_code == 200
    ticket_id = first.json()["data"]["ticket_id"]
    open_ticket(auth_env.client, token2, incident="INC-5002")

    listing1 = auth_env.client.get(OPEN_PATH, headers=bearer(token1))
    assert listing1.status_code == 200
    items1 = listing1.json()["data"]["items"]
    assert listing1.json()["data"]["total"] == 1
    assert items1[0]["ticket_id"] == ticket_id

    detail = auth_env.client.get(f"{OPEN_PATH}/{ticket_id}", headers=bearer(token1))
    assert detail.status_code == 200
    assert detail.json()["data"]["messages"] == []

    other = auth_env.client.get(f"{OPEN_PATH}/{ticket_id}", headers=bearer(token2))
    assert other.status_code == 404

    missing = auth_env.client.get(f"{OPEN_PATH}/{uuid.uuid4()}", headers=bearer(token1))
    assert missing.status_code == 404


def test_redaction_flow_and_br_sup_002(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    _email, token, _session = register_user(auth_env, sent_emails)
    opened = open_ticket(auth_env.client, token, incident="INC-6001")
    ticket_id = opened.json()["data"]["ticket_id"]

    auth_env.execute(
        "UPDATE support_requests SET description = :desc WHERE id = :id",
        desc="login pakai password = rahasia123456",
        id=ticket_id,
    )

    bad_summary = auth_env.client.post(
        f"/api/v1/support/tickets/{ticket_id}/redactions",
        json={
            "targets": ["description", "attachments"],
            "redacted_summary": "password = rahasia123456 masih tertulis",
        },
        headers=headers(bearer(token), key=key()),
    )
    assert bad_summary.status_code == 422, bad_summary.text
    assert (
        auth_env.scalar(
            "SELECT redacted_summary FROM support_requests WHERE id = :id", id=ticket_id
        )
        is None
    )
    assert auth_env.scalar("SELECT version FROM support_requests WHERE id = :id", id=ticket_id) == 1

    partial = auth_env.client.post(
        f"/api/v1/support/tickets/{ticket_id}/redactions",
        json={"targets": ["attachments"], "redacted_summary": "ringkasan bersih"},
        headers=headers(bearer(token), key=key()),
    )
    assert partial.status_code == 422
    assert auth_env.scalar("SELECT version FROM support_requests WHERE id = :id", id=ticket_id) == 1

    idem = key()
    ok = auth_env.client.post(
        f"/api/v1/support/tickets/{ticket_id}/redactions",
        json={
            "targets": ["description", "attachments"],
            "redacted_summary": " kredensial dihapus ",
        },
        headers=headers(bearer(token), key=idem),
    )
    assert ok.status_code == 200, ok.text
    data = ok.json()["data"]
    assert data["redacted_summary"] == " kredensial dihapus "
    assert data["event"] == "support.ticket_redacted.v1"
    assert data["version"] == 2

    row = auth_env.rows(
        "SELECT description, redacted_summary, version FROM support_requests WHERE id = :id",
        id=ticket_id,
    )[0]
    assert "rahasia123456" not in row["description"]
    assert "[REDACTED]" in row["description"]
    assert row["redacted_summary"] == " kredensial dihapus "
    assert row["version"] == 2

    replay = auth_env.client.post(
        f"/api/v1/support/tickets/{ticket_id}/redactions",
        json={
            "targets": ["description", "attachments"],
            "redacted_summary": " kredensial dihapus ",
        },
        headers=headers(bearer(token), key=idem),
    )
    assert replay.status_code == 200
    assert replay.json()["data"]["replayed"] is True
    assert auth_env.scalar("SELECT version FROM support_requests WHERE id = :id", id=ticket_id) == 2

    detail = auth_env.client.get(f"{OPEN_PATH}/{ticket_id}", headers=bearer(token))
    assert detail.json()["data"]["redacted_summary"] == " kredensial dihapus "


def test_access_request_created_with_owner_approval(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    _email, token, _session = register_user(auth_env, sent_emails)
    opened = open_ticket(auth_env.client, token, incident="INC-7001")
    ticket_id = opened.json()["data"]["ticket_id"]

    response = auth_env.client.post(
        "/api/v1/support/access-requests",
        json={"ticket_id": ticket_id, "reason": "Butuh bantuan admin untuk memeriksa pesanan"},
        headers=headers(bearer(token), key=key()),
    )
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["status"] == "requested"
    assert data["owner_approved"] is True
    assert data["event"] == "support.access_requested.v1"

    row = auth_env.rows("SELECT * FROM support_grants WHERE id = :id", id=data["grant_id"])[0]
    assert row["status"] == "requested"
    assert row["owner_approval"]["approved"] is True
    assert row["scope"]["ticket_ids"] == [ticket_id]

    duplicate = auth_env.client.post(
        "/api/v1/support/access-requests",
        json={"ticket_id": ticket_id, "reason": "Duplikat"},
        headers=headers(bearer(token), key=key()),
    )
    assert duplicate.status_code == 409


def test_admin_ticket_reply_requires_grant_and_filters_secrets(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    _email, token, _session = register_user(auth_env, sent_emails)
    opened = open_ticket(
        auth_env.client,
        token,
        incident="INC-8001",
        support_access_reason="Mohon admin memeriksa pesanan saya",
    )
    ticket_id = opened.json()["data"]["ticket_id"]
    grant_id = auth_env.scalar(
        "SELECT id FROM support_grants WHERE status = 'requested' ORDER BY created_at DESC LIMIT 1"
    )

    admin = make_admin(auth_env, "ticket-admin@example.test")

    no_grant = auth_env.client.get(f"/api/v1/admin/tickets/{ticket_id}", headers=admin)
    assert no_grant.status_code == 403

    from datetime import UTC, datetime, timedelta

    review = auth_env.client.post(
        "/api/v1/admin/requests",
        json={
            "grant_id": str(grant_id),
            "reason": "Verifikasi pesanan pelanggan",
            "expires_at": (datetime.now(UTC) + timedelta(hours=1)).isoformat(),
        },
        headers=headers(admin, key=key()),
    )
    assert review.status_code == 200, review.text
    assert review.json()["data"]["status"] == "reviewed"

    secret_reply = auth_env.client.post(
        f"/api/v1/admin/tickets/{ticket_id}/replies",
        json={"body": "berikut token: abcdef12345678901234", "attachments": []},
        headers=headers(admin, key=key()),
    )
    assert secret_reply.status_code == 422
    assert auth_env.scalar("SELECT count(*) FROM support_messages") == 0

    reply = auth_env.client.post(
        f"/api/v1/admin/tickets/{ticket_id}/replies",
        json={
            "body": "Kami sedang memeriksa pesanan Anda",
            "attachments": [{"name": "langkah.txt", "content": "langkah standar"}],
        },
        headers=headers(admin, key=key()),
    )
    assert reply.status_code == 200, reply.text
    assert reply.json()["data"]["author_role"] == "ADMIN"
    assert reply.json()["data"]["event"] == "tickets.verified.v1"

    message = auth_env.rows("SELECT * FROM support_messages WHERE request_id = :id", id=ticket_id)
    assert len(message) == 1
    assert message[0]["author_role"] == "ADMIN"
    assert message[0]["attachments"] == ["langkah.txt"]

    user_view = auth_env.client.get(f"{OPEN_PATH}/{ticket_id}", headers=bearer(token))
    assert user_view.status_code == 200
    messages = user_view.json()["data"]["messages"]
    assert len(messages) == 1
    assert messages[0]["author_role"] == "ADMIN"

    usage = auth_env.rows("SELECT action FROM audit_logs WHERE resource_type='support_grant'")
    assert {row["action"] for row in usage} >= {"support.ticket_replied"}

    admin_list = auth_env.client.get("/api/v1/admin/tickets", headers=admin)
    assert admin_list.status_code == 200
    assert admin_list.json()["data"]["total"] == 1


def test_user_cannot_call_admin_routes(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    _email, token, _session = register_user(auth_env, sent_emails)
    response = auth_env.client.get("/api/v1/admin/requests", headers=bearer(token))
    assert response.status_code == 403
    response = auth_env.client.get("/api/v1/admin/tickets", headers=bearer(token))
    assert response.status_code == 403
    response = auth_env.client.get("/api/v1/admin/accounts", headers=bearer(token))
    assert response.status_code == 403


def test_admin_reply_after_grant_revocation_is_denied_not_replayed(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    from datetime import UTC, datetime, timedelta

    _email, token, _session = register_user(auth_env, sent_emails)
    opened = open_ticket(
        auth_env.client,
        token,
        incident="INC-9001",
        support_access_reason="Mohon admin memeriksa pesanan saya",
    )
    assert opened.status_code == 200, opened.text
    ticket_id = opened.json()["data"]["ticket_id"]
    grant_id = auth_env.scalar(
        "SELECT id FROM support_grants WHERE status = 'requested' ORDER BY created_at DESC LIMIT 1"
    )
    request_id = auth_env.scalar(
        "SELECT request_id FROM support_grants WHERE id = :id", id=grant_id
    )
    admin = make_admin(auth_env, "replay-admin@example.test")
    review = auth_env.client.post(
        "/api/v1/admin/requests",
        json={
            "grant_id": str(grant_id),
            "reason": "Verifikasi pesanan",
            "expires_at": (datetime.now(UTC) + timedelta(hours=1)).isoformat(),
        },
        headers=headers(admin, key=key()),
    )
    assert review.status_code == 200, review.text

    idem = key()
    reply = auth_env.client.post(
        f"/api/v1/admin/tickets/{ticket_id}/replies",
        json={"body": "Sedang kami periksa", "attachments": []},
        headers=headers(admin, key=idem),
    )
    assert reply.status_code == 200, reply.text
    assert reply.json()["data"]["replayed"] is False

    second = make_second_admin(auth_env, "replay-admin2@example.test")
    auth_env.execute(
        "UPDATE auth_sessions SET revoked_at = :now, revoked_reason = 'test' "
        "WHERE user_id = (SELECT support_actor_id FROM support_grants WHERE id = :id) "
        "AND revoked_at IS NULL",
        now=datetime.now(UTC),
        id=grant_id,
    )
    revoked = auth_env.client.post(
        f"/api/v1/admin/support-grants/{grant_id}/revoke",
        json={"request_id": str(request_id)},
        headers=headers(second, key=key()),
    )
    assert revoked.status_code == 200, revoked.text

    replay = auth_env.client.post(
        f"/api/v1/admin/tickets/{ticket_id}/replies",
        json={"body": "Sedang kami periksa", "attachments": []},
        headers=headers(second, key=idem),
    )
    assert replay.status_code == 403, replay.text
    assert (
        auth_env.scalar(
            "SELECT count(*) FROM support_messages WHERE request_id = :id", id=ticket_id
        )
        == 1
    )

    read = auth_env.client.get(f"/api/v1/admin/tickets/{ticket_id}", headers=second)
    assert read.status_code == 403
    listing = auth_env.client.get("/api/v1/admin/tickets", headers=second)
    assert listing.status_code == 200
    assert listing.json()["data"]["total"] == 0

    expired_read = auth_env.client.get(f"/api/v1/admin/tickets/{ticket_id}", headers=admin)
    assert expired_read.status_code == 401
