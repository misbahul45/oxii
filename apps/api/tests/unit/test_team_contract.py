from __future__ import annotations

import hmac
import uuid
from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from main import create_app
from oxii.core.dependencies import get_identity
from oxii.core.errors import AppError, IdempotencyConflictError
from oxii.core.security import Identity
from oxii.modules.team.idempotency import (
    assert_matches,
    normalize_key,
    request_fingerprint,
)
from oxii.modules.team.models import TeamIdempotencyRecord
from oxii.modules.team.rbac import (
    ALL_PERMISSIONS,
    ALL_PERMISSIONS_SET,
    ALL_ROLES,
    BUILTIN_ROLE_PERMS,
    INVITABLE_ROLES,
    resolve_effective_permissions,
)
from oxii.modules.team.schemas import (
    TeamInvitationRevokeRequest,
    TeamInvitationTokenRequest,
    TeamInviteRequest,
    TeamMemberRemoveRequest,
    TeamPermissionUpdateRequest,
    TeamRoleUpdateRequest,
)
from oxii.modules.team.tokens import (
    generate_invite_token,
    hash_invite_token,
    verify_invite_token,
)

EXPECTED_OPERATIONS: list[tuple[str, str, str, bool, list[str]]] = [
    ("/api/v1/team/requests", "post", "201", True, []),
    ("/api/v1/team/invitations", "get", "200", False, ["status", "limit", "offset"]),
    ("/api/v1/team/invitations/{invitation_id}/revoke", "post", "200", True, []),
    ("/api/v1/team/invitations/accept", "post", "200", True, []),
    ("/api/v1/team/invitations/reject", "post", "200", True, []),
    ("/api/v1/team/members", "get", "200", False, ["limit", "offset"]),
    ("/api/v1/team/members/{member_id}/role", "patch", "200", True, []),
    ("/api/v1/team/members/{member_id}/remove", "post", "200", True, []),
    ("/api/v1/team/permissions", "get", "200", False, []),
    ("/api/v1/team/permissions", "patch", "200", True, []),
    ("/api/v1/team/activity", "get", "200", False, ["limit", "offset"]),
]

VALID_TOKEN = "a" * 32


def _fake_identity(role: str = "owner") -> Identity:
    return Identity(
        user_id=uuid.uuid4(),
        tenant_id=uuid.uuid4(),
        email="owner@example.test",
        role=role,
        source="session",
        session_id=uuid.uuid4(),
    )


def _client_with_identity(role: str = "owner") -> TestClient:
    app = create_app()
    app.dependency_overrides[get_identity] = lambda: _fake_identity(role)
    return TestClient(app, raise_server_exceptions=False)


def _unauthenticated_client() -> TestClient:
    return TestClient(create_app(), raise_server_exceptions=False)


def _header_names(operation: dict[str, Any]) -> set[str]:
    return {
        parameter["name"].lower()
        for parameter in operation.get("parameters", [])
        if parameter.get("in") == "header"
    }


def _query_names(operation: dict[str, Any]) -> set[str]:
    return {
        parameter["name"].lower()
        for parameter in operation.get("parameters", [])
        if parameter.get("in") == "query"
    }


def test_team_openapi_exposes_exact_eleven_operations() -> None:
    schema = create_app().openapi()
    team_paths = {
        path: ops for path, ops in schema["paths"].items() if path.startswith("/api/v1/team")
    }
    operation_pairs = {
        (path, method)
        for path, methods in team_paths.items()
        for method in methods
        if method in {"get", "post", "put", "patch", "delete"}
    }
    expected_pairs = {(path, method) for path, method, _, _, _ in EXPECTED_OPERATIONS}
    assert operation_pairs == expected_pairs
    assert len(operation_pairs) == 11


@pytest.mark.parametrize(
    ("path", "method", "status_code", "requires_idempotency", "query_params"),
    EXPECTED_OPERATIONS,
)
def test_team_openapi_contract_paths_statuses_and_headers(
    path: str,
    method: str,
    status_code: str,
    requires_idempotency: bool,
    query_params: list[str],
) -> None:
    schema = create_app().openapi()
    assert path in schema["paths"]
    assert method in schema["paths"][path]
    operation = schema["paths"][path][method]
    assert status_code in operation["responses"]
    if requires_idempotency:
        assert "idempotency-key" in _header_names(operation)
        idemp_params = [
            p
            for p in operation.get("parameters", [])
            if p.get("in") == "header" and p["name"].lower() == "idempotency-key"
        ]
        assert len(idemp_params) == 1
        assert idemp_params[0].get("required") is True
    for param in query_params:
        assert param in _query_names(operation)


@pytest.mark.parametrize(
    ("path", "method", "payload"),
    [
        ("/api/v1/team/requests", "post", {"email": "new@example.test", "role": "staff"}),
        (
            f"/api/v1/team/invitations/{uuid.uuid4()}/revoke",
            "post",
            {"expected_version": 1},
        ),
        ("/api/v1/team/invitations/accept", "post", {"token": VALID_TOKEN}),
        ("/api/v1/team/invitations/reject", "post", {"token": VALID_TOKEN}),
        (
            f"/api/v1/team/members/{uuid.uuid4()}/role",
            "patch",
            {"role": "manager", "expected_version": 1},
        ),
        (
            f"/api/v1/team/members/{uuid.uuid4()}/remove",
            "post",
            {"expected_version": 1},
        ),
        (
            "/api/v1/team/permissions",
            "patch",
            {"role": "staff", "permission": "jobs:write", "granted": True},
        ),
    ],
)
def test_team_mutations_require_idempotency_key_header(
    path: str, method: str, payload: dict[str, Any]
) -> None:
    with _client_with_identity() as client:
        response = client.request(method, path, json=payload)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize(
    ("path", "method", "payload"),
    [
        ("/api/v1/team/requests", "post", {"email": "new@example.test", "role": "staff"}),
        ("/api/v1/team/invitations", "get", None),
        (
            f"/api/v1/team/invitations/{uuid.uuid4()}/revoke",
            "post",
            {"expected_version": 1},
        ),
        ("/api/v1/team/invitations/accept", "post", {"token": VALID_TOKEN}),
        ("/api/v1/team/invitations/reject", "post", {"token": VALID_TOKEN}),
        ("/api/v1/team/members", "get", None),
        (
            f"/api/v1/team/members/{uuid.uuid4()}/role",
            "patch",
            {"role": "manager", "expected_version": 1},
        ),
        (
            f"/api/v1/team/members/{uuid.uuid4()}/remove",
            "post",
            {"expected_version": 1},
        ),
        ("/api/v1/team/permissions", "get", None),
        (
            "/api/v1/team/permissions",
            "patch",
            {"role": "staff", "permission": "jobs:write", "granted": True},
        ),
        ("/api/v1/team/activity", "get", None),
    ],
)
def test_team_endpoints_reject_unauthenticated_requests_with_401(
    path: str, method: str, payload: dict[str, Any] | None
) -> None:
    headers = {"Idempotency-Key": f"unauth-{uuid.uuid4().hex}"} if payload is not None else {}
    with _unauthenticated_client() as client:
        response = client.request(method, path, json=payload, headers=headers)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/team/invitations",
        "/api/v1/team/members",
        "/api/v1/team/activity",
    ],
)
@pytest.mark.parametrize(
    "query",
    [
        {"limit": 0},
        {"limit": 101},
        {"limit": -5},
        {"offset": -1},
    ],
)
def test_team_list_endpoints_enforce_pagination_bounds(path: str, query: dict[str, int]) -> None:
    with _client_with_identity() as client:
        response = client.get(path, params=query)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize(
    ("role", "expected"),
    [
        ("owner", ALL_PERMISSIONS_SET),
        (
            "admin",
            frozenset(
                {
                    "team:use",
                    "team:invite",
                    "team:manage_members",
                    "team:manage_roles",
                    "team:view_activity",
                    "workspace:use",
                    "workspace:configure",
                    "jobs:read",
                    "jobs:write",
                    "approvals:review",
                    "approvals:decide",
                    "audit:read",
                }
            ),
        ),
        (
            "manager",
            frozenset(
                {
                    "team:view_activity",
                    "workspace:use",
                    "jobs:read",
                    "jobs:write",
                    "approvals:review",
                }
            ),
        ),
        (
            "approver",
            frozenset({"workspace:use", "jobs:read", "approvals:review", "approvals:decide"}),
        ),
        ("staff", frozenset({"workspace:use", "jobs:read", "jobs:write"})),
        ("viewer", frozenset({"workspace:use", "jobs:read"})),
    ],
)
def test_rbac_builtin_permissions_for_every_role(role: str, expected: frozenset[str]) -> None:
    assert BUILTIN_ROLE_PERMS[role] == expected
    assert resolve_effective_permissions(role) == expected
    assert resolve_effective_permissions(role, None) == expected
    assert resolve_effective_permissions(role, {}) == expected


def test_rbac_role_constants_exclude_owner_from_invitable() -> None:
    assert "owner" not in INVITABLE_ROLES
    assert INVITABLE_ROLES == ("admin", "manager", "staff", "approver", "viewer")
    assert ALL_ROLES == ("owner", "admin", "manager", "staff", "approver", "viewer")


@pytest.mark.parametrize("unknown_role", ["", "superadmin", "Owner", "member", "guest"])
def test_rbac_unknown_role_returns_empty_permissions_even_with_overrides(
    unknown_role: str,
) -> None:
    assert resolve_effective_permissions(unknown_role) == frozenset()
    assert (
        resolve_effective_permissions(unknown_role, {perm: True for perm in ALL_PERMISSIONS})
        == frozenset()
    )


def test_rbac_owner_permissions_cannot_be_stripped_or_mutated_by_overrides() -> None:
    revoke_all = {perm: False for perm in ALL_PERMISSIONS}
    revoke_all["unknown:perm"] = True
    assert resolve_effective_permissions("owner", revoke_all) == ALL_PERMISSIONS_SET


@pytest.mark.parametrize("role", INVITABLE_ROLES)
def test_rbac_overrides_grant_revoke_and_ignore_unknown_permissions(role: str) -> None:
    base = BUILTIN_ROLE_PERMS[role]
    overrides = {
        "policies:manage": True,
        "workspace:use": False,
        "unknown:permission": True,
        "nonexistent:revoke": False,
    }
    effective = resolve_effective_permissions(role, overrides)
    assert "policies:manage" in effective
    assert "workspace:use" not in effective
    assert "unknown:permission" not in effective
    assert "nonexistent:revoke" not in effective
    assert effective == (base - {"workspace:use"}) | {"policies:manage"}


def test_tokens_generate_unique_urlsafe_values() -> None:
    generated = [generate_invite_token() for _ in range(200)]
    assert len(set(generated)) == 200
    for token in generated:
        assert len(token) >= 40
        assert " " not in token


def test_tokens_hash_is_deterministic_hmac_sha256_and_secret_sensitive() -> None:
    token = generate_invite_token()
    secret_a = "secret-alpha-123456"
    secret_b = "secret-beta-654321"
    digest_1 = hash_invite_token(token, secret_a)
    digest_2 = hash_invite_token(token, secret_a)
    digest_other_secret = hash_invite_token(token, secret_b)
    digest_other_token = hash_invite_token(generate_invite_token(), secret_a)
    assert digest_1 == digest_2
    assert len(digest_1) == 64
    assert all(ch in "0123456789abcdef" for ch in digest_1)
    assert digest_1 != digest_other_secret
    assert digest_1 != digest_other_token


def test_tokens_verify_rejects_wrong_secret_tampering_and_empty_inputs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    raw = generate_invite_token()
    secret = "super-secret-value"
    digest = hash_invite_token(raw, secret)
    calls: list[tuple[str, str]] = []
    real_compare = hmac.compare_digest

    def spy_compare(a: str, b: str) -> bool:
        calls.append((a, b))
        return real_compare(a, b)

    monkeypatch.setattr(hmac, "compare_digest", spy_compare)
    assert verify_invite_token(raw, digest, secret) is True
    assert len(calls) == 1

    tampered = raw[:-1] + ("A" if raw[-1] != "A" else "B")
    tampered_hash = digest[:-1] + ("0" if digest[-1] != "0" else "1")
    assert verify_invite_token(tampered, digest, secret) is False
    assert verify_invite_token(raw, tampered_hash, secret) is False
    assert verify_invite_token(raw, digest, "wrong-secret") is False
    assert verify_invite_token("", digest, secret) is False
    assert verify_invite_token(raw, "", secret) is False
    assert verify_invite_token(raw, digest, "") is False


def test_idempotency_normalize_key_bounds() -> None:
    assert normalize_key("  team-key-1  ") == "team-key-1"
    assert normalize_key("a") == "a"
    assert normalize_key("x" * 200) == "x" * 200
    for invalid in ("", "   ", "\t\n", "x" * 201):
        with pytest.raises(AppError) as exc_info:
            normalize_key(invalid)
        assert exc_info.value.code == "VALIDATION_ERROR"
        assert exc_info.value.status_code == 422


def test_idempotency_request_fingerprint_determinism_and_sensitivity() -> None:
    uid = uuid.UUID("1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d")
    fp1 = request_fingerprint("team_invite", uid, "a@example.test", {"b": 2, "a": 1})
    fp2 = request_fingerprint("team_invite", str(uid), "a@example.test", {"a": 1, "b": 2})
    assert fp1 == fp2
    assert len(fp1) == 64
    assert all(ch in "0123456789abcdef" for ch in fp1)
    assert fp1 != request_fingerprint("team_invite", uid, "b@example.test", {"a": 1, "b": 2})
    assert fp1 != request_fingerprint("team_revoke", uid, "a@example.test", {"a": 1, "b": 2})
    assert fp1 != request_fingerprint(uid, "team_invite", "a@example.test", {"a": 1, "b": 2})
    assert request_fingerprint(1) != request_fingerprint("1")
    assert request_fingerprint(True) != request_fingerprint(False)
    assert request_fingerprint(None) != request_fingerprint("")


def test_idempotency_assert_matches_raises_conflict_on_mismatch() -> None:
    record = TeamIdempotencyRecord(
        id=uuid.uuid4(),
        actor_user_id=uuid.uuid4(),
        idempotency_key="team-key-1",
        operation="team_invite",
        request_hash="hash-alpha",
        response_status=201,
        response_payload={"status": "invited"},
        expires_at=datetime.now(UTC),
    )
    assert_matches(record, operation="team_invite", request_hash="hash-alpha")
    with pytest.raises(IdempotencyConflictError) as exc_hash:
        assert_matches(record, operation="team_invite", request_hash="hash-beta")
    assert exc_hash.value.status_code == 409
    assert exc_hash.value.code == "IDEMPOTENCY_CONFLICT"

    with pytest.raises(IdempotencyConflictError) as exc_op:
        assert_matches(record, operation="team_member_remove", request_hash="hash-alpha")
    assert exc_op.value.status_code == 409
    assert exc_op.value.code == "IDEMPOTENCY_CONFLICT"


def test_invite_request_schema_validates_normalization_bounds_and_extra() -> None:
    parsed = TeamInviteRequest(
        email="  Alice.Smith@Example.TEST  ",
        role="manager",
        expires_in_hours=1,
        reason="r" * 500,
    )
    assert parsed.email == "alice.smith@example.test"
    assert parsed.expires_in_hours == 1
    assert parsed.reason == "r" * 500

    assert (
        TeamInviteRequest(
            email="bob@example.test", role="viewer", expires_in_hours=336
        ).expires_in_hours
        == 336
    )

    for role in INVITABLE_ROLES:
        assert TeamInviteRequest(email="role@example.test", role=role).role == role

    for bad_role in ("owner", "superadmin", ""):
        with pytest.raises(ValidationError):
            TeamInviteRequest(email="bad@example.test", role=bad_role)

    for bad_email in (
        "",
        "   ",
        "not-an-email",
        "a@b",
        "a b@example.com",
        "a" * 315 + "@b.com",
        123,
    ):
        with pytest.raises(ValidationError):
            TeamInviteRequest(email=bad_email, role="staff")

    for bad_hours in (0, -1, 337):
        with pytest.raises(ValidationError):
            TeamInviteRequest(email="h@example.test", role="staff", expires_in_hours=bad_hours)

    with pytest.raises(ValidationError):
        TeamInviteRequest(email="r@example.test", role="staff", reason="r" * 501)

    with pytest.raises(ValidationError):
        TeamInviteRequest(email="p@example.test", role="staff", permissions=["jobs:read"])

    for extra_field, extra_value in (
        ("tenant_id", str(uuid.uuid4())),
        ("status", "accepted"),
        ("token_hash", "0" * 64),
        ("invited_by_user_id", str(uuid.uuid4())),
    ):
        with pytest.raises(ValidationError):
            TeamInviteRequest(email="m@example.test", role="staff", **{extra_field: extra_value})


def test_other_team_request_schemas_validate_bounds_and_forbid_extra() -> None:
    assert TeamInvitationRevokeRequest(expected_version=1, reason="r" * 500).expected_version == 1
    for bad_version in (0, -1):
        with pytest.raises(ValidationError):
            TeamInvitationRevokeRequest(expected_version=bad_version)
        with pytest.raises(ValidationError):
            TeamRoleUpdateRequest(role="staff", expected_version=bad_version)
        with pytest.raises(ValidationError):
            TeamMemberRemoveRequest(expected_version=bad_version)

    with pytest.raises(ValidationError):
        TeamInvitationRevokeRequest(expected_version=1, reason="r" * 501)
    with pytest.raises(ValidationError):
        TeamInvitationRevokeRequest.model_validate({"expected_version": 1, "status": "revoked"})

    assert TeamInvitationTokenRequest(token="  " + "x" * 16 + "  ").token == "x" * 16
    assert len(TeamInvitationTokenRequest(token="y" * 256).token) == 256
    for bad_token in ("", "short", "a" * 15, "b" * 257, 12345):
        with pytest.raises(ValidationError):
            TeamInvitationTokenRequest(token=bad_token)
    with pytest.raises(ValidationError):
        TeamInvitationTokenRequest.model_validate(
            {"token": VALID_TOKEN, "tenant_id": str(uuid.uuid4())}
        )

    with pytest.raises(ValidationError):
        TeamRoleUpdateRequest(role="owner", expected_version=1)
    with pytest.raises(ValidationError):
        TeamRoleUpdateRequest(role="staff", expected_version=1, reason="r" * 501)
    with pytest.raises(ValidationError):
        TeamRoleUpdateRequest.model_validate(
            {"role": "staff", "expected_version": 1, "tenant_id": str(uuid.uuid4())}
        )

    valid_remove = TeamMemberRemoveRequest(
        expected_version=2, reassign_to_user_id=uuid.uuid4(), reason="r" * 500
    )
    assert valid_remove.expected_version == 2
    with pytest.raises(ValidationError):
        TeamMemberRemoveRequest(expected_version=1, reason="r" * 501)
    with pytest.raises(ValidationError):
        TeamMemberRemoveRequest(expected_version=1, reassign_to_user_id="not-a-uuid")
    with pytest.raises(ValidationError):
        TeamMemberRemoveRequest.model_validate({"expected_version": 1, "status": "revoked"})

    perm_req = TeamPermissionUpdateRequest(
        role="manager", permission="  jobs:write  ", granted=False
    )
    assert perm_req.permission == "jobs:write"
    with pytest.raises(ValidationError):
        TeamPermissionUpdateRequest(role="owner", permission="jobs:write", granted=False)
    with pytest.raises(ValidationError):
        TeamPermissionUpdateRequest(role="unknown", permission="jobs:write", granted=True)
    with pytest.raises(ValidationError):
        TeamPermissionUpdateRequest(role="staff", permission="bad:perm", granted=True)
    with pytest.raises(ValidationError):
        TeamPermissionUpdateRequest.model_validate(
            {
                "role": "staff",
                "permission": "jobs:write",
                "granted": True,
                "tenant_id": str(uuid.uuid4()),
            }
        )


@pytest.mark.parametrize(
    ("path", "method", "payload"),
    [
        ("/api/v1/team/requests", "post", {"email": "x@example.test", "role": "owner"}),
        (
            "/api/v1/team/requests",
            "post",
            {"email": "bad-email", "role": "staff"},
        ),
        (
            "/api/v1/team/requests",
            "post",
            {"email": "x@example.test", "role": "staff", "expires_in_hours": 0},
        ),
        (
            "/api/v1/team/requests",
            "post",
            {"email": "x@example.test", "role": "staff", "expires_in_hours": 337},
        ),
        (
            "/api/v1/team/requests",
            "post",
            {"email": "x@example.test", "role": "staff", "reason": "r" * 501},
        ),
        (
            "/api/v1/team/requests",
            "post",
            {"email": "x@example.test", "role": "staff", "tenant_id": str(uuid.uuid4())},
        ),
        (
            "/api/v1/team/requests",
            "post",
            {"email": "x@example.test", "role": "staff", "status": "accepted"},
        ),
        (
            "/api/v1/team/requests",
            "post",
            {"email": "x@example.test", "role": "staff", "token_hash": "a" * 64},
        ),
        (
            f"/api/v1/team/members/{uuid.uuid4()}/role",
            "patch",
            {"role": "owner", "expected_version": 1},
        ),
        (
            f"/api/v1/team/members/{uuid.uuid4()}/role",
            "patch",
            {"role": "staff", "expected_version": 0},
        ),
        (
            f"/api/v1/team/members/{uuid.uuid4()}/remove",
            "post",
            {"expected_version": 0},
        ),
        (
            "/api/v1/team/permissions",
            "patch",
            {"role": "owner", "permission": "jobs:write", "granted": False},
        ),
        (
            "/api/v1/team/permissions",
            "patch",
            {"role": "staff", "permission": "not:valid", "granted": True},
        ),
        (
            "/api/v1/team/permissions",
            "patch",
            {"role": "admin", "permission": "team:manage_permissions", "granted": True},
        ),
        (
            f"/api/v1/team/invitations/{uuid.uuid4()}/revoke",
            "post",
            {"expected_version": -1},
        ),
    ],
)
def test_team_http_endpoints_reject_invalid_payloads_with_422(
    path: str, method: str, payload: dict[str, Any]
) -> None:
    with _client_with_identity() as client:
        response = client.request(
            method,
            path,
            json=payload,
            headers={"Idempotency-Key": f"val-{uuid.uuid4().hex}"},
        )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
