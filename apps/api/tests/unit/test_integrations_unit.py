from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from oxii.core.errors import AppError, ErrorCode
from oxii.core.security import Identity
from oxii.modules.integrations.commands import (
    ConnectIntegration,
    DisconnectIntegration,
    DisconnectIntegrationInput,
)
from oxii.modules.integrations.domain import (
    CONNECTED_EVENT,
    DISCONNECTED_EVENT,
    PROVIDER_CATALOG,
    SCOPE_CATALOG_READ,
    SCOPE_CATALOG_WRITE,
    assert_read_only_request,
    connection_uuid,
    normalize_scopes,
    provider_demands_write,
    resolve_provider,
)

pytestmark = pytest.mark.unit

SLUG = "my-shop"


def test_provider_registry_is_concrete_and_least_privilege_shaped() -> None:
    assert set(PROVIDER_CATALOG) == {
        "shopee_catalog",
        "tokopedia_catalog",
        "pos_catalog",
        "marketplace_sync_pro",
    }
    for spec in PROVIDER_CATALOG.values():
        assert spec.read_scopes, spec.provider
        assert SCOPE_CATALOG_READ in spec.read_scopes
        assert spec.write_scopes, spec.provider
        assert not set(spec.read_scopes) & set(spec.write_scopes)
    pro = PROVIDER_CATALOG["marketplace_sync_pro"]
    assert provider_demands_write(pro) == [SCOPE_CATALOG_WRITE]
    shopee = PROVIDER_CATALOG["shopee_catalog"]
    assert provider_demands_write(shopee) == []


def test_resolve_provider_rejects_unknown_provider() -> None:
    spec = resolve_provider("Shopee_Catalog")
    assert spec.provider == "shopee_catalog"
    with pytest.raises(AppError) as exc:
        resolve_provider("not-a-real-provider")
    assert exc.value.status_code == 422
    assert exc.value.code == ErrorCode.VALIDATION_ERROR


def test_scope_helpers_enforce_least_privilege() -> None:
    spec = PROVIDER_CATALOG["pos_catalog"]
    assert normalize_scopes([" catalog:read ", "catalog:read", "inventory:read"]) == [
        "catalog:read",
        "inventory:read",
    ]
    assert_read_only_request(spec, ["catalog:read", "inventory:read"])
    with pytest.raises(AppError) as exc:
        assert_read_only_request(spec, ["catalog:write"])
    assert exc.value.status_code == 422
    with pytest.raises(AppError) as exc:
        assert_read_only_request(spec, ["unknown:scope"])
    assert exc.value.status_code == 422
    with pytest.raises(AppError):
        normalize_scopes(["   "])


def test_connection_uuid_is_deterministic_and_tenant_scoped() -> None:
    tenant = uuid4()
    first = connection_uuid(tenant, "shopee_catalog", "shop-1")
    assert first == connection_uuid(tenant, "Shopee_Catalog", " shop-1 ")
    assert first != connection_uuid(uuid4(), "shopee_catalog", "shop-1")
    assert first != connection_uuid(tenant, "tokopedia_catalog", "shop-1")
    assert isinstance(first, UUID)


def test_connect_schema_validation() -> None:
    with pytest.raises(ValidationError):
        ConnectIntegration.model_validate({"workspace_slug": SLUG, "provider": ""})
    with pytest.raises(ValidationError):
        ConnectIntegration.model_validate(
            {
                "workspace_slug": SLUG,
                "provider": "shopee_catalog",
                "external_account_ref": "shop-1",
                "scopes": [f"scope-{i}" for i in range(17)],
            }
        )
    with pytest.raises(ValidationError):
        ConnectIntegration.model_validate(
            {
                "workspace_slug": SLUG,
                "provider": "shopee_catalog",
                "external_account_ref": "shop-1",
                "extra": "forbidden",
            }
        )
    cmd = ConnectIntegration.model_validate(
        {
            "workspace_slug": SLUG,
            "provider": "shopee_catalog",
            "external_account_ref": "shop-1",
            "scopes": ["catalog:read"],
            "expected_version": 2,
        }
    )
    assert cmd.scopes == ["catalog:read"]
    assert cmd.expected_version == 2


def test_receipt_digest_ignores_correlation_id() -> None:
    body = {
        "workspace_slug": SLUG,
        "provider": "shopee_catalog",
        "external_account_ref": "shop-1",
    }
    actor = Identity(uuid4(), uuid4(), "owner@example.test", "owner", "session", uuid4())
    first = ConnectIntegration.model_validate({**body, "correlation_id": "req-aaaa-1111"})
    second = ConnectIntegration.model_validate({**body, "correlation_id": "req-bbbb-2222"})
    assert first.receipt_digest(actor) == second.receipt_digest(actor)
    changed = ConnectIntegration.model_validate({**body, "external_account_ref": "shop-2"})
    assert first.receipt_digest(actor) != changed.receipt_digest(actor)


def test_disconnect_schema_requires_version_and_path_id() -> None:
    with pytest.raises(ValidationError):
        DisconnectIntegrationInput.model_validate({"workspace_slug": SLUG, "expected_version": 0})
    integration_id = uuid4()
    cmd = DisconnectIntegration.model_validate(
        {"workspace_slug": SLUG, "expected_version": 3, "integration_id": str(integration_id)}
    )
    assert cmd.integration_id == integration_id
    assert cmd.expected_version == 3


def test_event_names_match_registry() -> None:
    assert CONNECTED_EVENT == "integrations.connected.v1"
    assert DISCONNECTED_EVENT == "integration.disconnected.v1"
