import pytest
from fastapi.testclient import TestClient

from main import create_app


@pytest.mark.integration
def test_readiness_reports_connected_services() -> None:
    with TestClient(create_app()) as client:
        response = client.get("/api/v1/system/ready")

    assert response.status_code == 200
    assert response.json()["status"] == "ready"
