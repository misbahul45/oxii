import pytest
from fastapi.testclient import TestClient

from oxii.modules.auth.schemas import MeResponse, PublicUser
from oxii.modules.workspaces.business_schemas import (
    BusinessProfileData,
    BusinessProfileResponse,
    BusinessProvisionResponse,
)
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

BUSINESS = "/api/v1/business"
ME = "/api/v1/auth/me"


def _me(client: TestClient, headers: dict[str, str]) -> PublicUser:
    response = client.get(ME, headers=headers)
    assert response.status_code == 200
    return MeResponse.model_validate_json(response.content, strict=True).data


def _business(
    client: TestClient, user: PublicUser, headers: dict[str, str], key: str
) -> BusinessProfileData:
    posted = client.post(BUSINESS, headers={**headers, "Idempotency-Key": key}, json={})
    assert posted.status_code == 200
    result = BusinessProvisionResponse.model_validate_json(posted.content, strict=True).data
    read = client.get(BUSINESS, headers=headers)
    assert read.status_code == 200
    profile = BusinessProfileResponse.model_validate_json(read.content, strict=True).data
    assert result.business_id == profile.business_id == user.tenant_id
    assert result.owner_user_id == profile.owner_user_id == user.id
    assert result.ownership_status == profile.ownership_status == "verified"
    assert result.status == profile.status == "ACTIVE"
    assert result.profile == profile
    return profile


def test_dep_bil_001_business_isolation_and_revoked_session_replay(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    client = auth_env.client
    email_a, token_a, session_a = _register_verified(auth_env, sent_emails)
    email_b, token_b, session_b = _register_verified(auth_env, sent_emails)
    headers_a, headers_b = _bearer(token_a), _bearer(token_b)
    a, b = _me(client, headers_a), _me(client, headers_b)
    assert (a.email, b.email) == (email_a, email_b)
    assert a.role == b.role == "USER"
    assert session_a != session_b

    initial_key = _key()
    first = _business(client, a, headers_a, initial_key)
    second = _business(client, b, headers_b, initial_key)
    assert first.business_id != second.business_id
    assert first.owner_user_id != second.owner_user_id
    assert first.version == second.version == 1

    for field, value in (
        ("business_id", second.business_id),
        ("tenant_id", b.tenant_id),
        ("owner_user_id", b.id),
    ):
        rejected = client.post(
            BUSINESS, headers={**headers_a, "Idempotency-Key": _key()}, json={field: str(value)}
        )
        assert rejected.status_code == 422
        assert rejected.json()["error"]["code"] == "VALIDATION_ERROR"

    saved = client.post(
        "/api/v1/profile",
        headers={**headers_a, "Idempotency-Key": _key()},
        json={"expected_version": first.version, "business_name": "Sample Shop A"},
    )
    assert saved.status_code == 200
    replay_key = _key()
    current = _business(client, a, headers_a, replay_key)
    assert current == BusinessProfileResponse.model_validate_json(saved.content, strict=True).data
    assert current.business_name == "Sample Shop A"
    assert current.version == first.version + 1
    assert _business(client, a, headers_a, replay_key) == current
    assert _business(client, b, headers_b, _key()) == second

    revoked = client.post(
        "/api/v1/auth/sessions/revoke",
        headers={**headers_a, "Idempotency-Key": _key()},
        json={"session_id": session_a},
    )
    assert revoked.status_code == 200
    assert revoked.json()["data"] == {"session_id": session_a, "revoked": True}
    for denied in (
        client.get(ME, headers=headers_a),
        client.get(BUSINESS, headers=headers_a),
        client.post(BUSINESS, headers={**headers_a, "Idempotency-Key": replay_key}, json={}),
    ):
        assert denied.status_code == 401
        assert denied.json()["error"]["code"] == "UNAUTHORIZED"
        assert "data" not in denied.json()
    assert _me(client, headers_b) == b
    assert _business(client, b, headers_b, _key()) == second
