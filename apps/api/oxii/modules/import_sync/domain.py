from __future__ import annotations

import hashlib
import json
import re
import uuid
from typing import Any
from uuid import UUID

from oxii.core.errors import AppError, ErrorCode

JOB_KIND = "import_job"
ROW_KIND = "import_row"
IMPORT_REQUEST_KIND = "import_request"

JOB_UPLOADED = "uploaded"
JOB_VALIDATED = "validated"
JOB_CONFIRMED = "confirmed"
JOB_FAILED = "failed"

ROW_PENDING = "pending"
ROW_VALID = "valid"
ROW_CONFLICT = "conflict"
ROW_APPLIED = "applied"
ROW_FAILED = "failed"

VALIDATED_EVENT = "import_sync.validated.v1"
CONFIRMED_EVENT = "import.partially_confirmed.v1"

REASON_MISSING_SKU_COLUMN = "missing_sku_column"

MAPPING_FIELDS = ("sku", "name", "price")

MAX_ROWS = 1000


def normalize_mapping(raw: dict[str, str]) -> dict[str, str]:
    cleaned: dict[str, str] = {}
    for field, column in raw.items():
        key = field.strip().lower()
        value = column.strip()
        if key not in MAPPING_FIELDS:
            raise AppError(
                ErrorCode.VALIDATION_ERROR,
                f"Unsupported mapping field: {field}",
                422,
            )
        if not value:
            raise AppError(
                ErrorCode.VALIDATION_ERROR,
                f"Mapping for {key} must reference a column",
                422,
            )
        cleaned[key] = value
    return cleaned


def file_checksum(rows: list[dict[str, Any]]) -> str:
    canonical = json.dumps(rows, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def import_uuid(tenant_id: UUID, checksum: str) -> UUID:
    return uuid.uuid5(uuid.NAMESPACE_URL, f"oxii:import:{tenant_id}:{checksum}")


def row_uuid(import_id: UUID, row_number: int) -> UUID:
    return uuid.uuid5(uuid.NAMESPACE_URL, f"oxii:import-row:{import_id}:{row_number}")


def parse_price(raw: Any) -> int | None:
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        return None
    if isinstance(raw, bool):
        raise ValueError("price_invalid")
    if isinstance(raw, (int, float)):
        if isinstance(raw, float) and not raw.is_integer():
            raise ValueError("price_invalid")
        value = int(raw)
    else:
        text = str(raw).strip()
        if not re.fullmatch(r"[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+", text):
            raise ValueError("price_invalid")
        value = int(text.replace(",", ""))
    if value < 0:
        raise ValueError("price_invalid")
    return value
