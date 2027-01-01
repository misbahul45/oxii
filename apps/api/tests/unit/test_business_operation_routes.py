import re
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from main import create_app
from oxii.core.config import AppEnv, get_settings

COMMAND_PATHS = (
    "command-center/requests",
    "strategy/requests",
    "market-intelligence/requests",
    "marketing/requests",
    "sales/requests",
    "inbox/requests",
    "customers/requests",
    "catalog/requests",
    "inventory/requests",
    "procurement/requests",
    "finance/requests",
    "analytics/requests",
    "digital-twin/requests",
    "sandbox/requests",
    "outcome/requests",
    "command-center/period",
    "strategy/reviews",
    "market/compare",
    "campaigns/{campaign_id}/approval",
    "orders/{order_id}/cancel",
    "customers/{customer_id}/contact",
    "products/{product_id}/archive",
    "stock-reservations/{reservation_id}/release",
    "purchase-orders/{order_id}/receipts",
    "finance/income",
    "analytics/period-comparison",
    "digital-twin/snapshots/compare",
    "sandbox/scenarios/compare",
    "outcomes/feedback",
    "orders/{order_id}/payments",
    "orders/{order_id}/returns",
    "orders/{order_id}/fulfillment",
    "stock-transfers",
    "stock-reconciliations",
)


@pytest.mark.parametrize("env", [AppEnv.DEVELOPMENT, AppEnv.PRODUCTION])
def test_business_operations_require_session_and_idempotency(monkeypatch, env: AppEnv) -> None:
    monkeypatch.setattr(get_settings(), "app_env", env)
    app = create_app()
    paths = app.openapi()["paths"]
    client = TestClient(app)
    for section in ("commerce", "growth", "insights"):
        assert client.get(f"/api/v1/{section}?workspace_slug=test").status_code == 401
    for path in COMMAND_PATHS:
        operation = paths[f"/api/v1/{path}"]["post"]
        url = re.sub(r"\{\w+\}", str(uuid4()), f"/api/v1/{path}")
        assert (
            client.post(url, json={}, headers={"Idempotency-Key": str(uuid4())}).status_code == 401
        )
        assert any(
            param["name"].lower() == "idempotency-key" and param["required"]
            for param in operation["parameters"]
        )
    assert "/api/v1/leads/{lead_id}/assignment" not in paths


def test_help_returns_only_public_links_without_a_session() -> None:
    client = TestClient(create_app())
    for _ in range(2):
        response = client.get("/api/v1/help")
        assert response.status_code == 200
        assert "set-cookie" not in response.headers
        assert response.json() == {
            "data": {"guide": "/help", "privacy": "/help#privacy"},
            "request_id": response.headers["x-request-id"],
        }
