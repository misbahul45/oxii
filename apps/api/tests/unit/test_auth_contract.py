from __future__ import annotations

import uuid

from fastapi.testclient import TestClient
from pydantic import ValidationError

from main import create_app
from oxii.core.errors import IdempotencyConflictError, UnauthorizedError
from oxii.core.security import Identity, create_session_token, decode_session_token
from oxii.modules.auth.idempotency import assert_matches, normalize_key
from oxii.modules.auth.mail import backoff_seconds
from oxii.modules.auth.models import AuthIdempotencyRecord
from oxii.modules.auth.schemas import RegistrationRequest
from oxii.modules.auth.tokens import bucket_key, derive_token, fingerprint, hash_token


def test_registration_contract_is_public_and_idempotent() -> None:
    schema = create_app().openapi()
    operation = schema["paths"]["/api/v1/authentication/requests"]["post"]
    assert "202" in operation["responses"]
    assert "security" not in operation
    assert any(
        parameter["name"].lower() == "idempotency-key" for parameter in operation["parameters"]
    )
    request_schema = schema["components"]["schemas"]["RegistrationRequest"]
    assert set(request_schema["required"]) == {"email", "password"}
    assert request_schema["properties"]["password"]["minLength"] == 12
    assert request_schema["properties"]["password"]["maxLength"] == 128


def test_auth_lifecycle_contract_paths_and_status_codes() -> None:
    schema = create_app().openapi()
    expected = {
        "/api/v1/auth/email/verify": "200",
        "/api/v1/auth/password/reset": "202",
        "/api/v1/auth/password/reset/confirm": "200",
        "/api/v1/auth/sessions/revoke": "200",
        "/api/v1/auth/account/deactivate": "200",
    }
    for path, status in expected.items():
        operation = schema["paths"][path]["post"]
        assert status in operation["responses"]
        assert any(
            parameter["name"].lower() == "idempotency-key"
            for parameter in operation.get("parameters", [])
        )


def test_registration_requires_idempotency_key() -> None:
    with TestClient(create_app(), raise_server_exceptions=False) as client:
        response = client.post(
            "/api/v1/authentication/requests",
            json={"email": "owner@example.test", "password": "correct horse battery"},
        )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_registration_rejects_short_password_and_invalid_email() -> None:
    with TestClient(create_app(), raise_server_exceptions=False) as client:
        short = client.post(
            "/api/v1/authentication/requests",
            json={"email": "owner@example.test", "password": "short"},
            headers={"Idempotency-Key": "unit-short"},
        )
        invalid = client.post(
            "/api/v1/authentication/requests",
            json={"email": "not-an-email", "password": "correct horse battery"},
            headers={"Idempotency-Key": "unit-invalid"},
        )
    assert short.status_code == 422
    assert invalid.status_code == 422
    assert short.json()["error"]["code"] == "VALIDATION_ERROR"


def test_verify_and_reset_reject_malformed_tokens() -> None:
    with TestClient(create_app(), raise_server_exceptions=False) as client:
        verify = client.post(
            "/api/v1/auth/email/verify",
            json={"token": "short"},
            headers={"Idempotency-Key": "unit-verify"},
        )
        reset = client.post(
            "/api/v1/auth/password/reset",
            json={"email": "owner@example.test"},
        )
    assert verify.status_code == 422
    assert reset.status_code == 422


def test_internal_maintenance_endpoint_rejects_unsigned_request() -> None:
    with TestClient(create_app(), raise_server_exceptions=False) as client:
        response = client.post("/internal/auth/deliveries/retry", json={"limit": 10})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_SIGNATURE"


def test_registration_schema_normalizes_email_and_bounds_password() -> None:
    parsed = RegistrationRequest(email="  Owner@Example.TEST ", password="correct horse battery")
    assert parsed.email == "owner@example.test"
    for password in ("too-short", "x" * 129):
        try:
            RegistrationRequest(email="owner@example.test", password=password)
        except ValidationError:
            continue
        raise AssertionError("password bounds were not enforced")


def test_issued_tokens_are_unique_and_stored_only_as_digests() -> None:
    token_id = uuid.uuid4()
    secret = uuid.uuid4().hex
    first = derive_token(secret=secret, token_id=token_id, purpose="verify")
    second = derive_token(secret=secret, token_id=uuid.uuid4(), purpose="verify")
    assert first == derive_token(secret=secret, token_id=token_id, purpose="verify")
    assert first != derive_token(secret=secret, token_id=token_id, purpose="reset")
    first_hash = hash_token(first)
    assert first != second
    assert first != first_hash
    assert len(first_hash) == 64
    assert first_hash != hash_token(second)


def test_fingerprints_and_bucket_keys_hide_inputs() -> None:
    assert fingerprint("register", "a@example.test") == fingerprint("register", "a@example.test")
    assert fingerprint("register", "a@example.test") != fingerprint("register", "b@example.test")
    assert fingerprint("register", "a@example.test") != fingerprint(
        "password_reset_request", "a@example.test"
    )
    bucket = bucket_key("registration", "203.0.113.10")
    assert "203.0.113.10" not in bucket
    assert bucket.startswith("registration:")


def test_idempotency_key_normalization_and_conflict() -> None:
    assert normalize_key("  key-1 ") == "key-1"
    for invalid in ("", "   ", "x" * 201):
        try:
            normalize_key(invalid)
        except Exception as error:
            assert getattr(error, "code", None) == "VALIDATION_ERROR"
            continue
        raise AssertionError("invalid idempotency key was accepted")

    record = AuthIdempotencyRecord(
        id=uuid.uuid4(),
        idempotency_key="key-1",
        operation="register",
        request_hash="hash",
        outcome="pending_verification",
    )
    assert_matches(record, operation="register", request_hash="hash")
    try:
        assert_matches(record, operation="register", request_hash="other")
    except IdempotencyConflictError:
        pass
    else:
        raise AssertionError("idempotency conflict was not raised")


def test_delivery_backoff_grows_and_is_capped() -> None:
    assert backoff_seconds(1) == 30
    assert backoff_seconds(2) == 60
    assert backoff_seconds(3) == 120
    assert backoff_seconds(20) == 3600


def test_session_token_carries_revocable_session_id() -> None:
    user_id = uuid.uuid4()
    tenant_id = uuid.uuid4()
    session_id = uuid.uuid4()
    secret = uuid.uuid4().hex
    token = create_session_token(
        user_id=user_id,
        tenant_id=tenant_id,
        email="owner@example.test",
        role="owner",
        secret=secret,
        ttl_seconds=60,
        session_id=session_id,
    )
    identity = decode_session_token(token, secret)
    assert identity.session_id == session_id
    assert identity.user_id == user_id
    assert identity.tenant_id == tenant_id
    assert identity.source == "session"

    try:
        decode_session_token(token, uuid.uuid4().hex)
    except UnauthorizedError:
        pass
    else:
        raise AssertionError("token was accepted with a different secret")


def test_identity_defaults_to_no_session_for_service_callers() -> None:
    identity = Identity(
        user_id=uuid.uuid4(), tenant_id=uuid.uuid4(), email="a@b.test", role="member"
    )
    assert identity.session_id is None
