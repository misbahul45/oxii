from __future__ import annotations

from typing import Any
from uuid import UUID, uuid4

from pydantic import Field
from sqlalchemy import select

from oxii.core.errors import AppError, ErrorCode
from oxii.modules.audit.repository import create_audit_log
from oxii.modules.foundation.models import Product, ProductPrice
from oxii.modules.import_sync.domain import (
    CONFIRMED_EVENT,
    IMPORT_REQUEST_KIND,
    JOB_CONFIRMED,
    JOB_KIND,
    JOB_UPLOADED,
    JOB_VALIDATED,
    MAX_ROWS,
    REASON_MISSING_SKU_COLUMN,
    ROW_APPLIED,
    ROW_CONFLICT,
    ROW_FAILED,
    ROW_KIND,
    ROW_PENDING,
    ROW_VALID,
    VALIDATED_EVENT,
    file_checksum,
    import_uuid,
    normalize_mapping,
    parse_price,
    row_uuid,
)
from oxii.modules.integrations.domain import CONNECTION_KIND, STATE_CONNECTED
from oxii.modules.workspace.operations import (
    BusinessCommand,
    Context,
    Data,
    WorkspaceInput,
)


def _public_row(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "row_id": row.get("row_id"),
        "import_id": row.get("import_id"),
        "row_number": row.get("row_number"),
        "source_key": row.get("source_key"),
        "state": row.get("state"),
        "validation_errors": row.get("validation_errors", []),
        "target_id": row.get("target_id"),
    }


async def _preview_payload(ctx: Context, job: dict[str, Any]) -> Data:
    rows = await ctx.find(ROW_KIND, import_id=str(job["import_id"]))
    ordered = sorted(rows, key=lambda row: row.get("row_number", 0))
    return {
        "status": job["state"],
        "import_id": job["import_id"],
        "source_name": job.get("source_name"),
        "connection_id": job.get("connection_id"),
        "mapping": job.get("mapping", {}),
        "file_checksum": job.get("file_checksum"),
        "summary": job.get("summary", {}),
        "version": job.get("version", 1),
        "reason": job.get("reason"),
        "confirmed_at": job.get("confirmed_at"),
        "rows": [_public_row(row) for row in ordered],
    }


class PreviewImportInput(WorkspaceInput):
    source_name: str = Field(min_length=1, max_length=200)
    mapping: dict[str, str] = Field(min_length=1)
    rows: list[dict[str, Any]] = Field(min_length=1, max_length=MAX_ROWS)
    connection_id: UUID | None = None
    expected_version: int | None = Field(default=None, ge=1)
    correlation_id: str | None = Field(default=None, max_length=128, exclude=True)


class PreviewImport(PreviewImportInput, BusinessCommand):
    legacy_role = "owner"

    async def apply(self, ctx: Context) -> Data:
        mapping = normalize_mapping(self.mapping)
        if self.connection_id is not None:
            connection = await ctx.lookup(CONNECTION_KIND, self.connection_id)
            if connection is None or connection.get("state") != STATE_CONNECTED:
                raise AppError(
                    ErrorCode.EXECUTION_CONFLICT,
                    "Integration connection is not active",
                    409,
                )
        checksum = file_checksum(self.rows)
        import_id = import_uuid(ctx.actor.tenant_id, checksum)
        existing = await ctx.lookup(JOB_KIND, import_id)
        if (
            existing is not None
            and self.expected_version is not None
            and self.expected_version != existing.get("version", 1)
        ):
            raise AppError(
                ErrorCode.VERSION_CONFLICT,
                "Import was updated by another request; reload and retry",
                409,
            )
        if existing is not None and existing.get("state") in {JOB_VALIDATED, JOB_CONFIRMED}:
            return await _preview_payload(ctx, existing)

        base_version = existing.get("version", 0) if existing else 0
        now_iso = ctx.now.isoformat()
        request_detail = {
            "request_id": self.correlation_id,
            "import_id": str(import_id),
            "source_name": self.source_name,
        }

        sku_column = mapping.get("sku") or ""
        name_column = mapping.get("name")
        price_column = mapping.get("price")
        columns_present = {key for row in self.rows for key in row}
        if not sku_column or sku_column not in columns_present:
            version = base_version + 1
            job: Data = {
                "import_id": str(import_id),
                "connection_id": str(self.connection_id) if self.connection_id else None,
                "source_name": self.source_name,
                "file_checksum": checksum,
                "mapping": mapping,
                "state": JOB_UPLOADED,
                "reason": REASON_MISSING_SKU_COLUMN,
                "summary": {"total": len(self.rows), "valid": 0, "conflicts": len(self.rows)},
                "started_by": str(ctx.actor.user_id),
                "created_at": existing.get("created_at") if existing else now_iso,
                "updated_at": now_iso,
                "confirmed_at": None,
                "version": version,
            }
            await ctx.put(JOB_KIND, import_id, job)
            for row_number, row in enumerate(self.rows, start=1):
                await ctx.put(
                    ROW_KIND,
                    row_uuid(import_id, row_number),
                    {
                        "row_id": str(row_uuid(import_id, row_number)),
                        "import_id": str(import_id),
                        "row_number": row_number,
                        "source_key": None,
                        "payload": row,
                        "validation_errors": [REASON_MISSING_SKU_COLUMN],
                        "state": ROW_PENDING,
                        "target_id": None,
                    },
                )
            await ctx.put(
                IMPORT_REQUEST_KIND,
                uuid4(),
                {**request_detail, "status": JOB_UPLOADED, "reason": REASON_MISSING_SKU_COLUMN},
            )
            await ctx.db.flush()
            return {
                "status": JOB_UPLOADED,
                "reason": REASON_MISSING_SKU_COLUMN,
                "import_id": str(import_id),
                "source_name": self.source_name,
                "summary": job["summary"],
                "version": version,
                "request_id": self.correlation_id,
                "rows": [],
            }

        seen: dict[str, int] = {}
        staged: list[dict[str, Any]] = []
        skus: list[str] = []
        for row_number, row in enumerate(self.rows, start=1):
            raw_sku = str(row.get(sku_column) or "").strip()
            errors: list[str] = []
            if not raw_sku:
                errors.append("sku_missing")
            elif raw_sku in seen:
                errors.append("duplicate_sku_in_file")
            else:
                seen[raw_sku] = row_number
                skus.append(raw_sku)
            name = str(row.get(name_column) or "").strip() if name_column else ""
            if not name:
                errors.append("name_missing")
            price: int | None = None
            if price_column and row.get(price_column) not in (None, ""):
                try:
                    price = parse_price(row.get(price_column))
                except ValueError:
                    errors.append("price_invalid")
            staged.append(
                {
                    "row_number": row_number,
                    "source_key": raw_sku or None,
                    "payload": row,
                    "sku": raw_sku,
                    "name": name,
                    "price": price,
                    "errors": errors,
                }
            )

        existing_skus: set[str] = set()
        if skus:
            existing_skus = set(
                await ctx.db.scalars(
                    select(Product.sku).where(
                        Product.tenant_id == ctx.actor.tenant_id,
                        Product.sku.in_(skus),
                    )
                )
            )

        valid_count = 0
        conflict_count = 0
        for item in staged:
            if item["sku"] and item["sku"] in existing_skus:
                item["errors"].append("sku_exists_in_catalog")
            if item["errors"]:
                conflict_count += 1
                state = ROW_CONFLICT
            else:
                valid_count += 1
                state = ROW_VALID
            await ctx.put(
                ROW_KIND,
                row_uuid(import_id, item["row_number"]),
                {
                    "row_id": str(row_uuid(import_id, item["row_number"])),
                    "import_id": str(import_id),
                    "row_number": item["row_number"],
                    "source_key": item["source_key"],
                    "payload": item["payload"],
                    "validation_errors": item["errors"],
                    "state": state,
                    "target_id": None,
                },
            )

        version = base_version + 1
        job = {
            "import_id": str(import_id),
            "connection_id": str(self.connection_id) if self.connection_id else None,
            "source_name": self.source_name,
            "file_checksum": checksum,
            "mapping": mapping,
            "state": JOB_VALIDATED,
            "reason": None,
            "summary": {
                "total": len(self.rows),
                "valid": valid_count,
                "conflicts": conflict_count,
            },
            "started_by": str(ctx.actor.user_id),
            "created_at": existing.get("created_at") if existing else now_iso,
            "updated_at": now_iso,
            "confirmed_at": None,
            "version": version,
        }
        await ctx.put(JOB_KIND, import_id, job)
        await ctx.put(
            IMPORT_REQUEST_KIND,
            uuid4(),
            {**request_detail, "status": JOB_VALIDATED, "version": version},
        )
        await create_audit_log(
            ctx.db,
            tenant_id=ctx.actor.tenant_id,
            user_id=ctx.actor.user_id,
            action=VALIDATED_EVENT,
            resource_type=JOB_KIND,
            resource_id=str(import_id),
            details={
                "event": VALIDATED_EVENT,
                "version": version,
                "correlation_id": self.correlation_id or str(import_id),
                "summary": job["summary"],
            },
        )
        await ctx.db.flush()
        result = await _preview_payload(ctx, job)
        result["request_id"] = self.correlation_id
        return result


class ConfirmImportInput(WorkspaceInput):
    expected_version: int = Field(ge=1)
    mapping: dict[str, str] | None = None
    correlation_id: str | None = Field(default=None, max_length=128, exclude=True)


class ConfirmImport(ConfirmImportInput, BusinessCommand):
    legacy_role = "owner"

    import_id: UUID

    async def apply(self, ctx: Context) -> Data:
        job = await ctx.get(JOB_KIND, self.import_id)
        if job.get("state") != JOB_VALIDATED:
            raise AppError(
                ErrorCode.EXECUTION_CONFLICT,
                "Import is not in validated state",
                409,
            )
        if job.get("version", 1) != self.expected_version:
            raise AppError(
                ErrorCode.VERSION_CONFLICT,
                "Import was updated by another request; reload and retry",
                409,
            )
        if self.mapping is not None and normalize_mapping(self.mapping) != job.get("mapping"):
            raise AppError(
                ErrorCode.EXECUTION_CONFLICT,
                "Mapping changed after preview; re-run the preview first",
                409,
            )
        mapping = job.get("mapping", {})
        sku_column = mapping.get("sku")
        name_column = mapping.get("name")
        price_column = mapping.get("price")

        rows = await ctx.find(ROW_KIND, import_id=str(self.import_id))
        ordered = sorted(rows, key=lambda row: row.get("row_number", 0))
        valid_rows = [row for row in ordered if row.get("state") == ROW_VALID]
        conflict_rows = [row for row in ordered if row.get("state") == ROW_CONFLICT]

        skus = [str(row.get("payload", {}).get(sku_column) or "") for row in valid_rows]
        duplicates: set[str] = {sku for sku in skus if skus.count(sku) > 1}
        if skus:
            existing_skus = set(
                await ctx.db.scalars(
                    select(Product.sku).where(
                        Product.tenant_id == ctx.actor.tenant_id,
                        Product.sku.in_(skus),
                    )
                )
            )
            duplicates |= set(skus) & existing_skus
        if duplicates:
            raise AppError(
                ErrorCode.EXECUTION_CONFLICT,
                "Duplicate SKU conflict: " + ", ".join(sorted(duplicates)),
                409,
            )

        now_iso = ctx.now.isoformat()
        applied = 0
        for row in valid_rows:
            payload = row.get("payload", {})
            sku = str(payload.get(sku_column) or "").strip()
            name = str(payload.get(name_column) or "").strip() if name_column else sku
            product = Product(tenant_id=ctx.actor.tenant_id, sku=sku, name=name)
            ctx.db.add(product)
            await ctx.db.flush()
            price = None
            if price_column and payload.get(price_column) not in (None, ""):
                price = parse_price(payload.get(price_column))
            if price is not None:
                ctx.db.add(
                    ProductPrice(
                        tenant_id=ctx.actor.tenant_id,
                        product_id=product.id,
                        effective_at=ctx.now,
                        amount=price,
                    )
                )
                await ctx.db.flush()
            updated_row = {
                **row,
                "state": ROW_APPLIED,
                "target_id": str(product.id),
                "validation_errors": [],
            }
            await ctx.put(ROW_KIND, row_uuid(self.import_id, row["row_number"]), updated_row)
            applied += 1

        failed = 0
        for row in conflict_rows:
            updated_row = {**row, "state": ROW_FAILED}
            await ctx.put(ROW_KIND, row_uuid(self.import_id, row["row_number"]), updated_row)
            failed += 1

        version = job.get("version", 1) + 1
        summary = {
            "total": len(ordered),
            "applied": applied,
            "failed": failed,
            "valid": applied,
            "conflicts": failed,
        }
        updated_job = {
            **job,
            "state": JOB_CONFIRMED,
            "summary": summary,
            "confirmed_at": now_iso,
            "updated_at": now_iso,
            "version": version,
        }
        await ctx.put(JOB_KIND, self.import_id, updated_job)
        await create_audit_log(
            ctx.db,
            tenant_id=ctx.actor.tenant_id,
            user_id=ctx.actor.user_id,
            action=CONFIRMED_EVENT,
            resource_type=JOB_KIND,
            resource_id=str(self.import_id),
            details={
                "event": CONFIRMED_EVENT,
                "version": version,
                "correlation_id": self.correlation_id or str(self.import_id),
                "summary": summary,
            },
        )
        await ctx.db.flush()
        result = await _preview_payload(ctx, updated_job)
        result["status"] = JOB_CONFIRMED
        result["request_id"] = self.correlation_id
        result["applied"] = applied
        result["failed"] = failed
        return result
