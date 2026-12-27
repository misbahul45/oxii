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


def test_readiness_reports_infrastructure_failure(monkeypatch: MonkeyPatch) -> None:
    def unavailable(_: object) -> None:
        raise RuntimeError("database unavailable")

    monkeypatch.setattr("oxii.api.system_router.create_engine", unavailable)
    with TestClient(create_app(), raise_server_exceptions=False) as client:
        response = client.get("/ready")
    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"
