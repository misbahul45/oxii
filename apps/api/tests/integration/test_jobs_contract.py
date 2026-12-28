from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from main import create_app
from oxii.core.dependencies import get_identity
from oxii.core.security import Identity


@pytest.mark.integration
def test_summary_route_uses_authenticated_tenant() -> None:
    app = create_app()
    identity = Identity(user_id=uuid4(), tenant_id=uuid4(), email="test@example.com", role="member")
    app.dependency_overrides[get_identity] = lambda: identity

    with TestClient(app) as client:
        response = client.get("/api/v1/jobs/summary")

    assert response.status_code == 200
    assert response.json()["data"]["total"] == 0


def test_job_submission_accepts_json_body_and_idempotency_header() -> None:
    schema = create_app().openapi()
    operation = schema["paths"]["/api/v1/jobs"]["post"]
    assert "application/json" in operation["requestBody"]["content"]
    assert any(
        parameter["name"].lower() == "idempotency-key" for parameter in operation["parameters"]
    )


@pytest.mark.parametrize(
    "path",
    [
        "/internal/jobs/execute",
        "/api/internal/jobs/execute",
        "/api/internal/jobs/recover-dispatch",
    ],
)
def test_internal_delivery_rejects_unsigned_request(path: str) -> None:
    with TestClient(create_app()) as client:
        response = client.post(
            path, json={"job_id": str(uuid4()), "dispatch_id": str(uuid4())}
        )
    assert response.status_code == 401


def test_agent_list_returns_registered_agents() -> None:
    app = create_app()
    identity = Identity(user_id=uuid4(), tenant_id=uuid4(), email="test@example.com", role="member")
    app.dependency_overrides[get_identity] = lambda: identity
    with TestClient(app) as client:
        response = client.get("/api/v1/agents")
    assert response.status_code == 200
    assert any(agent["id"] == "business_reasoner" for agent in response.json()["data"]["items"])
