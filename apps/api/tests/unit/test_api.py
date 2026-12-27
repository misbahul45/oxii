from fastapi.testclient import TestClient

from main import create_app


def test_job_listing_requires_authentication() -> None:
    with TestClient(create_app(), raise_server_exceptions=False) as client:
        response = client.get("/api/v1/jobs/")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"
    assert response.json()["request_id"] == response.headers["x-request-id"]
