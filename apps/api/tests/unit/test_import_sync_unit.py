from uuid import uuid4

import pytest
from pydantic import ValidationError

from oxii.core.errors import AppError, ErrorCode
from oxii.core.security import Identity
from oxii.modules.import_sync.commands import ConfirmImport, ConfirmImportInput, PreviewImport
from oxii.modules.import_sync.domain import (
    CONFIRMED_EVENT,
    VALIDATED_EVENT,
    file_checksum,
    import_uuid,
    normalize_mapping,
    parse_price,
    row_uuid,
)

pytestmark = pytest.mark.unit

SLUG = "my-shop"

ROWS = [
    {"sku": "SKU-1", "name": "Coffee", "price": "15000"},
    {"sku": "SKU-2", "name": "Tea", "price": 12000},
]


def test_event_names_match_registry() -> None:
    assert VALIDATED_EVENT == "import_sync.validated.v1"
    assert CONFIRMED_EVENT == "import.partially_confirmed.v1"


def test_normalize_mapping_requires_sku_and_known_fields() -> None:
    assert normalize_mapping({"sku": "SKU", "name": "Nama", "price": "Harga"}) == {
        "sku": "SKU",
        "name": "Nama",
        "price": "Harga",
    }
    assert normalize_mapping({"name": "Nama"}) == {"name": "Nama"}
    with pytest.raises(AppError) as exc:
        normalize_mapping({"sku": "SKU", "warehouse": "Gudang"})
    assert exc.value.code == ErrorCode.VALIDATION_ERROR
    with pytest.raises(AppError):
        normalize_mapping({"sku": "   "})


def test_file_checksum_and_ids_are_deterministic() -> None:
    checksum = file_checksum(ROWS)
    assert checksum == file_checksum(list(reversed(ROWS))[:0] + ROWS)
    assert checksum != file_checksum([*ROWS, {"sku": "SKU-3"}])
    tenant = uuid4()
    import_id = import_uuid(tenant, checksum)
    assert import_id == import_uuid(tenant, checksum)
    assert import_id != import_uuid(uuid4(), checksum)
    assert row_uuid(import_id, 1) == row_uuid(import_id, 1)
    assert row_uuid(import_id, 1) != row_uuid(import_id, 2)


def test_parse_price_accepts_rupiah_integers_only() -> None:
    assert parse_price("15000") == 15000
    assert parse_price(12000) == 12000
    assert parse_price("15,000") == 15000
    for malformed in ("1,5", "1,,000", "1,00,000", "1_000"):
        with pytest.raises(ValueError, match="price_invalid"):
            parse_price(malformed)
    assert parse_price(None) is None
    assert parse_price("") is None
    with pytest.raises(ValueError):
        parse_price("15000.5")
    with pytest.raises(ValueError):
        parse_price(-1)
    with pytest.raises(ValueError):
        parse_price("abc")
    with pytest.raises(ValueError):
        parse_price(True)


def test_preview_schema_validation() -> None:
    with pytest.raises(ValidationError):
        PreviewImport.model_validate(
            {"workspace_slug": SLUG, "source_name": "catalog.csv", "mapping": {}, "rows": ROWS}
        )
    with pytest.raises(ValidationError):
        PreviewImport.model_validate(
            {
                "workspace_slug": SLUG,
                "source_name": "catalog.csv",
                "mapping": {"sku": "sku"},
                "rows": [],
            }
        )
    with pytest.raises(ValidationError):
        PreviewImport.model_validate(
            {
                "workspace_slug": SLUG,
                "source_name": "catalog.csv",
                "mapping": {"sku": "sku"},
                "rows": ROWS,
                "extra": "forbidden",
            }
        )
    cmd = PreviewImport.model_validate(
        {
            "workspace_slug": SLUG,
            "source_name": "catalog.csv",
            "mapping": {"sku": "sku", "name": "name", "price": "price"},
            "rows": ROWS,
        }
    )
    assert len(cmd.rows) == 2


def test_confirm_schema_and_digest() -> None:
    with pytest.raises(ValidationError):
        ConfirmImportInput.model_validate({"workspace_slug": SLUG, "expected_version": 0})
    import_id = uuid4()
    cmd = ConfirmImport.model_validate(
        {"workspace_slug": SLUG, "expected_version": 1, "import_id": str(import_id)}
    )
    assert cmd.import_id == import_id
    actor = Identity(uuid4(), uuid4(), "owner@example.test", "owner", "session", uuid4())
    body = {"workspace_slug": SLUG, "expected_version": 1, "import_id": str(import_id)}
    first = ConfirmImport.model_validate({**body, "correlation_id": "req-aaaa-1111"})
    second = ConfirmImport.model_validate({**body, "correlation_id": "req-bbbb-2222"})
    assert first.receipt_digest(actor) == second.receipt_digest(actor)
    assert cmd.receipt_digest(actor) == first.receipt_digest(actor)
