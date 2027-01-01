from datetime import UTC, datetime, timedelta

import pytest

from tests.integration.support_case import open_ticket
from tests.integration.test_auth_lifecycle import (
    AuthEnv,
    _bearer,
    _key,
    _register_verified,
    auth_env,
    sent_emails,
)
from tests.integration.test_billing_plans import admin

__all__ = ["admin", "auth_env", "sent_emails"]
pytestmark = pytest.mark.integration


def test_platform_operator_has_no_implicit_access_to_business_data(
    auth_env: AuthEnv, admin: dict[str, str], sent_emails: list[dict[str, str]]
) -> None:
    client = auth_env.client
    _, token, _ = _register_verified(auth_env, sent_emails)
    user = _bearer(token)
    assert client.get("/api/v1/plans", headers=admin).status_code == 200
    for path in ("commerce", "growth", "insights", "multimodal"):
        result = client.get(f"/api/v1/{path}?workspace_slug=other", headers=admin)
        assert result.status_code == 403
    for path in ("accounts", "adjustments", "tickets", "administration/requests"):
        result = client.post(
            f"/api/v1/{path}", headers={**user, "Idempotency-Key": _key()}, json={}
        )
        assert result.status_code == 403, (path, result.status_code)
    assert client.post("/api/v1/auth/logout", headers=admin).status_code == 200
    assert client.get("/api/v1/plans", headers=admin).status_code == 401


def test_grant_authorizes_only_the_named_ticket_even_for_the_same_business(
    auth_env: AuthEnv, admin: dict[str, str], sent_emails: list[dict[str, str]]
) -> None:
    client = auth_env.client
    _, token, _ = _register_verified(auth_env, sent_emails)
    public = open_ticket(
        client, token, incident="INC-4030", support_access_reason="Periksa tiket ini"
    )
    assert public.status_code == 200, public.text
    ticket_id = public.json()["data"]["ticket_id"]
    private = open_ticket(client, token, incident="INC-4031", subject="Privat")
    assert private.status_code == 200
    private_id = private.json()["data"]["ticket_id"]
    grant_id = str(auth_env.scalar("SELECT id FROM support_grants WHERE status = 'requested'"))
    reviewed = client.post(
        "/api/v1/administration/requests",
        headers={**admin, "Idempotency-Key": _key()},
        json={
            "grant_id": grant_id,
            "expires_at": (datetime.now(UTC) + timedelta(hours=1)).isoformat(),
            "reason": "Periksa tiket",
        },
    )
    assert reviewed.status_code == 200, reviewed.text
    listing = client.get("/api/v1/admin/tickets", headers=admin).json()["data"]
    assert listing["total"] == 1
    assert [item["ticket_id"] for item in listing["items"]] == [ticket_id]
    assert "Privat" not in str(listing)
    assert client.get(f"/api/v1/admin/tickets/{private_id}", headers=admin).status_code == 403
    assert client.get(f"/api/v1/admin/tickets/{ticket_id}", headers=admin).status_code == 200
