from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from main import create_app
from oxii.core.dependencies import enforce_platform_boundary
from oxii.core.errors import ForbiddenError

PLATFORM = ("accounts", "adjustments", "tickets", "administration/requests")


@pytest.mark.parametrize("path", PLATFORM)
def test_only_admin_can_run_platform_commands(path: str) -> None:
    target = f"/api/v1/{path}"
    enforce_platform_boundary("ADMIN", "POST", target)
    for role in ("USER", "owner", "admin"):
        with pytest.raises(ForbiddenError):
            enforce_platform_boundary(role, "POST", target)
    with pytest.raises(ForbiddenError):
        enforce_platform_boundary("ADMIN", "POST", target + "/foreign")


@pytest.mark.parametrize(
    "path",
    [
        "support/requests",
        "multimodal/requests",
        "import-sync/requests",
        "integrations/requests",
        "payments",
        "usage",
        "subscriptions",
        "billing/limits",
        "commerce",
    ],
)
def test_customer_data_denies_platform_access(path: str) -> None:
    with pytest.raises(ForbiddenError):
        enforce_platform_boundary("ADMIN", "POST", "/api/v1/" + path)


def test_registered_d3_commands_reject_unauthenticated_requests() -> None:
    client = TestClient(create_app())
    paths = client.app.openapi()["paths"]
    for path in (
        "/api/v1/multimodal/requests",
        "/api/v1/integrations/requests",
        "/api/v1/import-sync/requests",
        "/api/v1/billing/requests",
        "/api/v1/support/requests",
        "/api/v1/administration/requests",
        "/api/v1/documents/{document_id}/corrections",
        "/api/v1/integrations/{integration_id}/disconnect",
        "/api/v1/imports/{import_id}/confirm",
        "/api/v1/billing/limits",
        "/api/v1/support/tickets/{ticket_id}/redactions",
        "/api/v1/admin/support-grants/{grant_id}/revoke",
        "/api/v1/plans",
        "/api/v1/subscriptions",
        "/api/v1/payments",
        "/api/v1/usage",
        "/api/v1/accounts",
        "/api/v1/adjustments",
        "/api/v1/tickets",
    ):
        assert "post" in paths[path]
        route = path
        for field in ("document_id", "integration_id", "import_id", "ticket_id", "grant_id"):
            route = route.replace("{" + field + "}", str(uuid4()))
        response = client.post(route, headers={"Idempotency-Key": str(uuid4())}, json={})
        assert response.status_code == 401, (path, response.status_code)
