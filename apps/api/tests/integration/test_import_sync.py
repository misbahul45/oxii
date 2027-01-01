from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from main import create_app
from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.core.dependencies import get_session_factory
from oxii.core.errors import AppError, ForbiddenError
from oxii.core.security import create_session_token
from oxii.modules.audit.models import AuditLog
from oxii.modules.foundation.models import Product
from oxii.modules.import_sync.commands import ConfirmImport, PreviewImport
from oxii.modules.import_sync.domain import (
    CONFIRMED_EVENT,
    JOB_KIND,
    JOB_UPLOADED,
    JOB_VALIDATED,
    REASON_MISSING_SKU_COLUMN,
    ROW_APPLIED,
    ROW_CONFLICT,
    ROW_FAILED,
    ROW_KIND,
    ROW_VALID,
    VALIDATED_EVENT,
)
from oxii.modules.workspace.models import WorkspaceRecord
from tests.integration.workspace_case import Shop

pytestmark = pytest.mark.integration

MAPPING = {"sku": "sku", "name": "name", "price": "price"}

ROWS = [
    {"sku": "SKU-A", "name": "Coffee", "price": "15000"},
    {"sku": "SKU-B", "name": "Tea", "price": 12000},
    {"sku": "SKU-A", "name": "Coffee duplicate", "price": "1"},
    {"sku": "", "name": "No SKU", "price": "5"},
]


async def _job(db: AsyncSession, tenant_id, import_id: str):
    return await db.scalar(
        select(WorkspaceRecord.payload).where(
            WorkspaceRecord.tenant_id == tenant_id,
            WorkspaceRecord.kind == JOB_KIND,
            WorkspaceRecord.id == import_id,
        )
    )


async def _rows(db: AsyncSession, tenant_id, import_id: str) -> list[dict]:
    payloads = await db.scalars(
        select(WorkspaceRecord.payload).where(
            WorkspaceRecord.tenant_id == tenant_id,
            WorkspaceRecord.kind == ROW_KIND,
        )
    )
    return sorted(
        (row for row in payloads if row["import_id"] == import_id),
        key=lambda row: row["row_number"],
    )


async def _audit_actions(db: AsyncSession, tenant_id) -> list[str]:
    return list(
        await db.scalars(
            select(AuditLog.action).where(
                AuditLog.tenant_id == tenant_id,
                AuditLog.action.in_([VALIDATED_EVENT, CONFIRMED_EVENT]),
            )
        )
    )


async def test_preview_separates_conflicts_before_apply() -> None:
    async with AsyncSession(create_engine(get_settings())) as db:
        shop = Shop(db)
        await shop.provision_user()
        db.add(Product(tenant_id=shop.tenant.id, sku="SKU-B", name="Existing Tea"))
        await db.flush()

        result = await shop.run(
            "USER",
            PreviewImport,
            workspace_slug=shop.tenant.slug,
            source_name="catalog.csv",
            mapping=MAPPING,
            rows=ROWS,
        )
        assert result["status"] == JOB_VALIDATED
        assert result["summary"] == {"total": 4, "valid": 1, "conflicts": 3}
        states = {row["row_number"]: row["state"] for row in result["rows"]}
        assert states == {1: ROW_VALID, 2: ROW_CONFLICT, 3: ROW_CONFLICT, 4: ROW_CONFLICT}
        errors = {row["row_number"]: row["validation_errors"] for row in result["rows"]}
        assert errors[2] == ["sku_exists_in_catalog"]
        assert errors[3] == ["duplicate_sku_in_file"]
        assert errors[4] == ["sku_missing"]

        import_id = result["import_id"]
        job = await _job(db, shop.tenant.id, import_id)
        assert job["state"] == JOB_VALIDATED
        assert job["mapping"] == MAPPING
        assert job["version"] == 1
        persisted = await _rows(db, shop.tenant.id, import_id)
        assert len(persisted) == 4
        assert await _audit_actions(db, shop.tenant.id) == [VALIDATED_EVENT]

        key = str(uuid4())
        replay = await shop.run(
            "USER",
            PreviewImport,
            key=key,
            workspace_slug=shop.tenant.slug,
            source_name="catalog.csv",
            mapping=MAPPING,
            rows=ROWS,
        )
        assert replay["status"] == JOB_VALIDATED
        assert replay["version"] == 1
        assert await _audit_actions(db, shop.tenant.id) == [VALIDATED_EVENT]


async def test_preview_halts_uploaded_when_sku_column_missing() -> None:
    async with AsyncSession(create_engine(get_settings())) as db:
        shop = Shop(db)
        await shop.provision_user()
        result = await shop.run(
            "USER",
            PreviewImport,
            workspace_slug=shop.tenant.slug,
            source_name="no-sku.csv",
            mapping={"name": "name"},
            rows=[{"name": "Coffee"}],
        )
        assert result["status"] == JOB_UPLOADED
        assert result["reason"] == REASON_MISSING_SKU_COLUMN
        job = await _job(db, shop.tenant.id, result["import_id"])
        assert job["state"] == JOB_UPLOADED
        assert job["reason"] == REASON_MISSING_SKU_COLUMN
        assert await _audit_actions(db, shop.tenant.id) == []

        result2 = await shop.run(
            "USER",
            PreviewImport,
            workspace_slug=shop.tenant.slug,
            source_name="no-sku.csv",
            mapping={"name": "name", "sku": "sku"},
            rows=[{"name": "Coffee", "sku": "SKU-NEW"}],
        )
        assert result2["status"] == JOB_VALIDATED
        assert await _audit_actions(db, shop.tenant.id) == [VALIDATED_EVENT]


async def test_confirm_applies_valid_rows_and_keeps_failed_rows() -> None:
    async with AsyncSession(create_engine(get_settings())) as db:
        shop = Shop(db)
        await shop.provision_user()
        db.add(Product(tenant_id=shop.tenant.id, sku="SKU-B", name="Existing Tea"))
        await db.flush()
        preview = await shop.run(
            "USER",
            PreviewImport,
            workspace_slug=shop.tenant.slug,
            source_name="catalog.csv",
            mapping=MAPPING,
            rows=ROWS,
        )
        import_id = preview["import_id"]
        key = str(uuid4())
        confirmed = await shop.run(
            "USER",
            ConfirmImport,
            key=key,
            workspace_slug=shop.tenant.slug,
            import_id=import_id,
            expected_version=1,
        )
        assert confirmed["status"] == "confirmed"
        assert confirmed["applied"] == 1
        assert confirmed["failed"] == 3

        products = await db.scalars(
            select(Product).where(
                Product.tenant_id == shop.tenant.id, Product.sku == "SKU-A"
            )
        )
        product = products.one()
        assert product.name == "Coffee"

        rows = await _rows(db, shop.tenant.id, import_id)
        states = {row["row_number"]: row["state"] for row in rows}
        assert states[1] == ROW_APPLIED
        assert states[2] == ROW_FAILED
        assert states[3] == ROW_FAILED
        assert states[4] == ROW_FAILED
        assert rows[0]["target_id"] == str(product.id)
        assert rows[1]["validation_errors"] == ["sku_exists_in_catalog"]

        job = await _job(db, shop.tenant.id, import_id)
        assert job["state"] == "confirmed"
        assert job["version"] == 2
        assert job["summary"]["applied"] == 1
        assert await _audit_actions(db, shop.tenant.id) == [VALIDATED_EVENT, CONFIRMED_EVENT]

        replay = await shop.run(
            "USER",
            ConfirmImport,
            key=key,
            workspace_slug=shop.tenant.slug,
            import_id=import_id,
            expected_version=1,
        )
        assert replay["status"] == "confirmed"
        assert await _audit_actions(db, shop.tenant.id) == [VALIDATED_EVENT, CONFIRMED_EVENT]


async def test_confirm_rejects_version_conflict_and_changed_mapping() -> None:
    async with AsyncSession(create_engine(get_settings())) as db:
        shop = Shop(db)
        await shop.provision_user()
        preview = await shop.run(
            "USER",
            PreviewImport,
            workspace_slug=shop.tenant.slug,
            source_name="catalog.csv",
            mapping=MAPPING,
            rows=ROWS[:2],
        )
        import_id = preview["import_id"]
        with pytest.raises(AppError) as exc:
            await shop.run(
                "USER",
                ConfirmImport,
                workspace_slug=shop.tenant.slug,
                import_id=import_id,
                expected_version=99,
            )
        assert exc.value.status_code == 409
        with pytest.raises(AppError) as exc:
            await shop.run(
                "USER",
                ConfirmImport,
                workspace_slug=shop.tenant.slug,
                import_id=import_id,
                expected_version=1,
                mapping={"sku": "sku", "name": "name", "price": "cost"},
            )
        assert exc.value.status_code == 409
        job = await _job(db, shop.tenant.id, import_id)
        assert job["state"] == JOB_VALIDATED
        assert job["version"] == 1


async def test_confirm_rejects_duplicate_conflict_from_concurrent_import() -> None:
    async with AsyncSession(create_engine(get_settings())) as db:
        shop = Shop(db)
        await shop.provision_user()
        rows_a = [{"sku": "SKU-X", "name": "A", "price": "100"}]
        rows_b = [{"sku": "SKU-X", "name": "B", "price": "200"}, {"sku": "SKU-Y", "name": "Y"}]
        preview_a = await shop.run(
            "USER",
            PreviewImport,
            workspace_slug=shop.tenant.slug,
            source_name="a.csv",
            mapping=MAPPING,
            rows=rows_a,
        )
        preview_b = await shop.run(
            "USER",
            PreviewImport,
            workspace_slug=shop.tenant.slug,
            source_name="b.csv",
            mapping=MAPPING,
            rows=rows_b,
        )
        confirmed_a = await shop.run(
            "USER",
            ConfirmImport,
            workspace_slug=shop.tenant.slug,
            import_id=preview_a["import_id"],
            expected_version=1,
        )
        assert confirmed_a["applied"] == 1
        with pytest.raises(AppError) as exc:
            await shop.run(
                "USER",
                ConfirmImport,
                workspace_slug=shop.tenant.slug,
                import_id=preview_b["import_id"],
                expected_version=1,
            )
        assert exc.value.status_code == 409
        assert "SKU-X" in exc.value.message
        job_b = await _job(db, shop.tenant.id, preview_b["import_id"])
        assert job_b["state"] == JOB_VALIDATED
        rows_b = await _rows(db, shop.tenant.id, preview_b["import_id"])
        assert all(row["state"] == ROW_VALID for row in rows_b)


async def test_confirm_requires_validated_state_and_tenant_ownership() -> None:
    async with AsyncSession(create_engine(get_settings())) as db:
        shop = Shop(db)
        await shop.provision_user()
        uploaded = await shop.run(
            "USER",
            PreviewImport,
            workspace_slug=shop.tenant.slug,
            source_name="no-sku.csv",
            mapping={"name": "name"},
            rows=[{"name": "Coffee"}],
        )
        with pytest.raises(AppError) as exc:
            await shop.run(
                "USER",
                ConfirmImport,
                workspace_slug=shop.tenant.slug,
                import_id=uploaded["import_id"],
                expected_version=1,
            )
        assert exc.value.status_code == 409

        other = Shop(db)
        await other.provision_user()
        with pytest.raises(ForbiddenError):
            await other.run(
                "USER",
                ConfirmImport,
                workspace_slug=other.tenant.slug,
                import_id=uploaded["import_id"],
                expected_version=1,
            )


async def test_import_sync_http_flow() -> None:
    engine = create_engine(get_settings())
    async with AsyncSession(engine) as db:
        shop = Shop(db)
        actor = await shop.provision_user()
        slug = shop.tenant.slug
        factory = async_sessionmaker(
            await db.connection(),
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        )
        app = create_app()
        app.dependency_overrides[get_session_factory] = lambda: factory
        token = create_session_token(
            user_id=actor.user_id,
            tenant_id=actor.tenant_id,
            email=actor.email,
            role=actor.role,
            session_id=actor.session_id,
            secret=get_settings().session_secret_value,
            ttl_seconds=300,
        )
        headers = {"Authorization": f"Bearer {token}"}

        async def call(method: str, path: str, body: dict | None = None, key: str | None = None):
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                request_headers = dict(headers)
                if key:
                    request_headers["Idempotency-Key"] = key
                return await client.request(
                    method, f"/api/v1{path}", json=body, headers=request_headers
                )

        preview_key = str(uuid4())
        preview = await call(
            "POST",
            "/import-sync/requests",
            {
                "workspace_slug": slug,
                "source_name": "catalog.csv",
                "mapping": MAPPING,
                "rows": ROWS,
            },
            key=preview_key,
        )
        assert preview.status_code == 200, preview.text
        preview_data = preview.json()["data"]
        assert preview_data["status"] == JOB_VALIDATED
        assert preview_data["summary"] == {"total": 4, "valid": 2, "conflicts": 2}
        import_id = preview_data["import_id"]

        retry = await call(
            "POST",
            "/import-sync/requests",
            {
                "workspace_slug": slug,
                "source_name": "catalog.csv",
                "mapping": MAPPING,
                "rows": ROWS,
            },
            key=preview_key,
        )
        assert retry.status_code == 200
        assert retry.json()["data"]["import_id"] == import_id

        readback = await call("GET", f"/imports/{import_id}?workspace_slug={slug}")
        assert readback.status_code == 200, readback.text
        readback_data = readback.json()["data"]
        assert readback_data["status"] == JOB_VALIDATED
        assert len(readback_data["rows"]) == 4

        preview_read = await call("GET", f"/import-sync/requests/{import_id}?workspace_slug={slug}")
        assert preview_read.status_code == 200
        assert preview_read.json()["data"]["import_id"] == import_id

        listing = await call("GET", f"/import-sync?workspace_slug={slug}")
        assert listing.status_code == 200
        assert any(job["import_id"] == import_id for job in listing.json()["data"]["items"])

        confirm = await call(
            "POST",
            f"/imports/{import_id}/confirm",
            {"workspace_slug": slug, "expected_version": 1},
            key=str(uuid4()),
        )
        assert confirm.status_code == 200, confirm.text
        confirm_data = confirm.json()["data"]
        assert confirm_data["status"] == "confirmed"
        assert confirm_data["applied"] == 2
        assert confirm_data["failed"] == 2

        after = await call("GET", f"/imports/{import_id}?workspace_slug={slug}")
        assert after.json()["data"]["status"] == "confirmed"

        missing_key = await call(
            "POST",
            "/import-sync/requests",
            {
                "workspace_slug": slug,
                "source_name": "x.csv",
                "mapping": MAPPING,
                "rows": ROWS[:1],
            },
        )
        assert missing_key.status_code == 422
