from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi.testclient import TestClient

from main import create_app
from oxii.core.security import Identity
from oxii.modules.auth.session_listing import repository as listing_repo
from oxii.modules.auth.session_listing.schemas import SessionListResponse, SessionSummary
from oxii.modules.auth.session_listing.service import SessionListingService


class _FakeSessionContext:
    async def __aenter__(self) -> object:
        return object()

    async def __aexit__(self, *_: object) -> bool:
        return False


def _session_factory() -> _FakeSessionContext:
    return _FakeSessionContext()


def _identity(session_id: uuid.UUID) -> Identity:
    return Identity(
        user_id=uuid.uuid4(),
        tenant_id=uuid.uuid4(),
        email="owner@example.test",
        role="owner",
        source="session",
        session_id=session_id,
    )


def _record(session_id: uuid.UUID, *, minutes_ago: int) -> SimpleNamespace:
    created = datetime.now(UTC) - timedelta(minutes=minutes_ago)
    return SimpleNamespace(
        id=session_id,
        created_at=created,
        expires_at=created + timedelta(hours=1),
    )


def test_session_list_contract_is_authenticated_and_returns_no_credentials() -> None:
    schema = create_app().openapi()
    operation = schema["paths"]["/api/v1/auth/sessions"]["get"]

    assert "200" in operation["responses"]
    assert "401" in operation["responses"]
    assert not any(
        parameter["name"].lower() == "idempotency-key"
        for parameter in operation.get("parameters", [])
    )
    summary = schema["components"]["schemas"]["SessionSummary"]
    assert set(summary["properties"]) == {"id", "created_at", "expires_at", "current"}
    assert set(summary["required"]) == {"id", "created_at", "expires_at", "current"}


def test_session_list_requires_a_bearer_session() -> None:
    with TestClient(create_app(), raise_server_exceptions=False) as client:
        anonymous = client.get("/api/v1/auth/sessions")
        malformed = client.get(
            "/api/v1/auth/sessions", headers={"authorization": "Bearer not-a-token"}
        )

    assert anonymous.status_code == 401
    assert malformed.status_code == 401
    assert anonymous.json()["error"]["code"] == "UNAUTHORIZED"


def test_service_marks_only_the_calling_session_as_current(monkeypatch: pytest.MonkeyPatch) -> None:
    current_id = uuid.uuid4()
    other_id = uuid.uuid4()
    identity = _identity(current_id)
    seen: dict[str, Any] = {}

    async def fake_list(
        _session: object,
        *,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        now: datetime,
    ) -> list[SimpleNamespace]:
        seen.update({"tenant_id": tenant_id, "user_id": user_id, "now": now})
        return [_record(current_id, minutes_ago=1), _record(other_id, minutes_ago=5)]

    monkeypatch.setattr(listing_repo, "list_active_sessions", fake_list)
    service = SessionListingService(session_factory=_session_factory)

    sessions = asyncio.run(service.list_sessions(identity=identity))

    assert [session.current for session in sessions] == [True, False]
    assert [session.id for session in sessions] == [current_id, other_id]
    assert seen["tenant_id"] == identity.tenant_id
    assert seen["user_id"] == identity.user_id
    assert seen["now"].tzinfo is not None


def test_service_without_a_session_id_lists_nothing_current(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    other_id = uuid.uuid4()
    identity = Identity(
        user_id=uuid.uuid4(),
        tenant_id=uuid.uuid4(),
        email="owner@example.test",
        role="owner",
        source="service",
        session_id=None,
    )

    async def fake_list(*_: object, **__: object) -> list[SimpleNamespace]:
        return [_record(other_id, minutes_ago=1)]

    monkeypatch.setattr(listing_repo, "list_active_sessions", fake_list)
    service = SessionListingService(session_factory=_session_factory)

    sessions = asyncio.run(service.list_sessions(identity=identity))

    assert [session.current for session in sessions] == [False]


def test_response_serializes_only_id_timestamps_and_current_flag() -> None:
    session_id = uuid.uuid4()
    created = datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)
    response = SessionListResponse(
        data={
            "sessions": [
                SessionSummary(
                    id=session_id,
                    created_at=created,
                    expires_at=created + timedelta(hours=8),
                    current=True,
                )
            ]
        },
        request_id="req-1234",
    )

    payload = response.model_dump(mode="json")

    assert payload["data"]["sessions"] == [
        {
            "id": str(session_id),
            "created_at": "2026-01-02T03:04:05Z",
            "expires_at": "2026-01-02T11:04:05Z",
            "current": True,
        }
    ]
