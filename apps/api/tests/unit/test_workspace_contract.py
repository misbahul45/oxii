from __future__ import annotations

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
from oxii.modules.workspaces.models import WorkspaceIdempotencyRecord

EXPECTED_OPERATIONS: list[tuple[str, str, str, bool, list[str]]] = [
    ("/api/v1/workspace/requests", "post", "200", True, []),
    ("/api/v1/workspaces/{workspace_id}/switch", "post", "200", True, []),
    ("/api/v1/workspaces", "get", "200", False, ["limit", "offset"]),
    ("/api/v1/workspaces", "post", "201", True, []),
    ("/api/v1/workspaces/current", "get", "200", False, []),
    ("/api/v1/workspaces/current", "patch", "200", True, []),
    ("/api/v1/workspaces/current/branches", "post", "201", True, []),
    ("/api/v1/workspaces/current/branches/{branch_id}", "patch", "200", True, []),
    ("/api/v1/workspaces/current/members", "get", "200", False, ["limit", "offset"]),
    ("/api/v1/workspaces/current/ownership/transfer", "post", "200", True, []),
    ("/api/v1/workspaces/current/archive", "post", "200", True, []),
]


def _fake_identity() -> Identity:
    return Identity(
        user_id=uuid.uuid4(),
        tenant_id=uuid.uuid4(),
        email="owner@example.test",
        role="owner",
        source="session",
        session_id=uuid.uuid4(),
    )


def _client_with_identity() -> TestClient:
    app = create_app()
    app.dependency_overrides[get_identity] = _fake_identity
    return TestClient(app, raise_server_exceptions=False)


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


@pytest.mark.parametrize(
    ("path", "method", "status_code", "requires_idempotency", "query_params"),
    EXPECTED_OPERATIONS,
)
def test_workspace_openapi_contract_paths_statuses_and_headers(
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
    for param in query_params:
        assert param in _query_names(operation)


@pytest.mark.parametrize(
    ("path", "method", "payload"),
    [
        ("/api/v1/workspace/requests", "post", {"slug": "toko-maju"}),
        (f"/api/v1/workspaces/{uuid.uuid4()}/switch", "post", {}),
        ("/api/v1/workspaces", "post", {"name": "Toko Baru", "slug": "toko-baru"}),
        ("/api/v1/workspaces/current", "patch", {"expected_version": 1, "name": "Toko Baru"}),
        (
            "/api/v1/workspaces/current/branches",
            "post",
            {"name": "Cabang Pusat", "code": "HQ-01"},
        ),
        (
            f"/api/v1/workspaces/current/branches/{uuid.uuid4()}",
            "patch",
            {"name": "Cabang Timur", "code": "ET-01"},
        ),
        (
            "/api/v1/workspaces/current/ownership/transfer",
            "post",
            {"new_owner_user_id": str(uuid.uuid4()), "expected_version": 1},
        ),
        ("/api/v1/workspaces/current/archive", "post", {"expected_version": 1}),
    ],
)
def test_workspace_mutations_require_idempotency_key(
    path: str, method: str, payload: dict[str, Any]
) -> None:
    with _client_with_identity() as client:
        response = client.request(method, path, json=payload)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize(
    "invalid_slug",
    ["", "   ", "ab", "A", "-leading", "trailing-", "has space", "bad_slug", "x" * 64],
)
def test_select_workspace_rejects_invalid_slugs(invalid_slug: str) -> None:
    with _client_with_identity() as client:
        response = client.post(
            "/api/v1/workspace/requests",
            json={"slug": invalid_slug},
            headers={"Idempotency-Key": "unit-slug-invalid"},
        )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize("bad_version", [0, -1])
def test_workspace_requests_reject_non_positive_expected_version(bad_version: int) -> None:
    with _client_with_identity() as client:
        select_res = client.post(
            "/api/v1/workspace/requests",
            json={"slug": "toko-maju", "expected_version": bad_version},
            headers={"Idempotency-Key": "unit-ver-select"},
        )
        switch_res = client.post(
            f"/api/v1/workspaces/{uuid.uuid4()}/switch",
            json={"expected_version": bad_version},
            headers={"Idempotency-Key": "unit-ver-switch"},
        )
        update_res = client.patch(
            "/api/v1/workspaces/current",
            json={"expected_version": bad_version, "name": "Toko"},
            headers={"Idempotency-Key": "unit-ver-update"},
        )
    assert select_res.status_code == 422
    assert switch_res.status_code == 422
    assert update_res.status_code == 422


def test_workspace_create_and_update_validate_currency_and_timezone() -> None:
    with _client_with_identity() as client:
        bad_currency = client.post(
            "/api/v1/workspaces",
            json={"name": "Toko", "slug": "toko-maju", "currency": "USD"},
            headers={"Idempotency-Key": "unit-curr-create"},
        )
        bad_tz = client.post(
            "/api/v1/workspaces",
            json={"name": "Toko", "slug": "toko-maju", "timezone": "Mars/Olympus"},
            headers={"Idempotency-Key": "unit-tz-create"},
        )
        bad_update_currency = client.patch(
            "/api/v1/workspaces/current",
            json={"expected_version": 1, "currency": "SGD"},
            headers={"Idempotency-Key": "unit-curr-update"},
        )
        bad_update_tz = client.patch(
            "/api/v1/workspaces/current",
            json={"expected_version": 1, "timezone": "Invalid/Zone"},
            headers={"Idempotency-Key": "unit-tz-update"},
        )
    assert bad_currency.status_code == 422
    assert bad_tz.status_code == 422
    assert bad_update_currency.status_code == 422
    assert bad_update_tz.status_code == 422


def test_workspace_schemas_normalize_slug_and_enforce_constraints() -> None:
    from oxii.modules.workspaces.schemas import (
        WorkspaceCreateRequest,
        WorkspaceSelectRequest,
        WorkspaceUpdateRequest,
    )

    selected = WorkspaceSelectRequest(slug="  Toko-Maju-01  ", expected_version=2)
    assert selected.slug == "toko-maju-01"
    assert selected.expected_version == 2

    created = WorkspaceCreateRequest(
        name="Toko Maju",
        slug="  TOKO-MAJU  ",
        currency="IDR",
        timezone="Asia/Jakarta",
        business_hours={"mon": {"open": "08:00", "close": "17:00"}},
    )
    assert created.slug == "toko-maju"
    assert created.currency == "IDR"
    assert created.timezone == "Asia/Jakarta"

    with pytest.raises(ValidationError):
        WorkspaceSelectRequest(slug="bad_slug")
    with pytest.raises(ValidationError):
        WorkspaceSelectRequest(slug="toko-maju", expected_version=0)
    with pytest.raises(ValidationError):
        WorkspaceCreateRequest(name="Toko", slug="toko-maju", currency="USD")
    with pytest.raises(ValidationError):
        WorkspaceCreateRequest(name="Toko", slug="toko-maju", timezone="Not/ATimezone")
    with pytest.raises(ValidationError):
        WorkspaceUpdateRequest(expected_version=0, name="Toko")
    with pytest.raises(ValidationError):
        WorkspaceUpdateRequest(expected_version=1, currency="EUR")
    with pytest.raises(ValidationError):
        WorkspaceUpdateRequest(expected_version=1, timezone="Nowhere/City")


def test_workspace_idempotency_key_normalization_and_hash_conflict() -> None:
    from oxii.modules.workspaces.idempotency import assert_matches, normalize_key

    assert normalize_key("  wsp-key-1 ") == "wsp-key-1"
    for invalid in ("", "   ", "x" * 201):
        with pytest.raises(AppError) as exc_info:
            normalize_key(invalid)
        assert exc_info.value.code == "VALIDATION_ERROR"

    record = WorkspaceIdempotencyRecord(
        id=uuid.uuid4(),
        actor_user_id=uuid.uuid4(),
        idempotency_key="wsp-key-1",
        operation="workspace_select",
        request_hash="hash-a",
        response_status=200,
        response_payload={"status": "active"},
        expires_at=datetime.now(UTC),
    )
    assert_matches(record, operation="workspace_select", request_hash="hash-a")

    with pytest.raises(IdempotencyConflictError):
        assert_matches(record, operation="workspace_select", request_hash="hash-b")
    with pytest.raises(IdempotencyConflictError):
        assert_matches(record, operation="workspace_switch", request_hash="hash-a")
