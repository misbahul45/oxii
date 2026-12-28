from __future__ import annotations

from uuid import UUID

from fastapi.testclient import TestClient
from pytest import MonkeyPatch

from main import create_app


def test_job_listing_requires_authentication() -> None:
    with TestClient(create_app(), raise_server_exceptions=False) as client:
        response = client.get("/api/v1/jobs/")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"
    assert response.json()["request_id"] == response.headers["x-request-id"]
    UUID(response.json()["request_id"])


def test_api_prefix_serves_liveness_and_existing_contract() -> None:
    with TestClient(create_app()) as client:
        for path in ("/api", "/api/health"):
            response = client.get(path)
            assert response.status_code == 200
            assert response.json() == {"status": "ok"}

        schema = client.get("/api/openapi.json")
        assert schema.status_code == 200
        assert schema.json() == client.get("/openapi.json").json()


def test_readiness_reports_infrastructure_failure(monkeypatch: MonkeyPatch) -> None:
    def unavailable(_: object) -> None:
        raise RuntimeError("database unavailable")

    monkeypatch.setattr("oxii.api.system_router.create_engine", unavailable)
    with TestClient(create_app(), raise_server_exceptions=False) as client:
        response = client.get("/ready")
    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"


class _AvailableSession:
    async def __aenter__(self) -> _AvailableSession:
        return self

    async def __aexit__(self, *_: object) -> None:
        return None

    async def execute(self, *_: object, **__: object) -> None:
        return None


class _AvailableEngine:
    async def dispose(self) -> None:
        return None


class _StubRedisService:
    def __init__(self, *, healthy: bool) -> None:
        self._healthy = healthy
        self.closed = False

    async def health(self) -> bool:
        return self._healthy

    async def close(self) -> None:
        self.closed = True


def _patch_available_database(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.setattr("oxii.api.system_router.create_engine", lambda _: _AvailableEngine())
    monkeypatch.setattr(
        "oxii.api.system_router.create_session_factory",
        lambda _: lambda: _AvailableSession(),
    )


def test_readiness_uses_provider_aware_redis_health(monkeypatch: MonkeyPatch) -> None:
    _patch_available_database(monkeypatch)
    service = _StubRedisService(healthy=True)
    monkeypatch.setattr("oxii.api.system_router.create_redis_service", lambda _: service)

    with TestClient(create_app(), raise_server_exceptions=False) as client:
        for path in ("/ready", "/api/ready"):
            response = client.get(path)
            assert response.status_code == 200
            assert response.json()["status"] == "ready"

    assert service.closed is True


def test_readiness_reports_unavailable_redis(monkeypatch: MonkeyPatch) -> None:
    _patch_available_database(monkeypatch)
    service = _StubRedisService(healthy=False)
    monkeypatch.setattr("oxii.api.system_router.create_redis_service", lambda _: service)

    with TestClient(create_app(), raise_server_exceptions=False) as client:
        response = client.get("/ready")

    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"
