from base64 import b64encode
from uuid import UUID, uuid4

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.core.errors import ForbiddenError, IdempotencyConflictError
from oxii.modules.foundation.models import FinancialTransaction
from oxii.modules.multimodal.receipts import CorrectReceipt, PreviewReceipt
from tests.integration.workspace_case import Shop
from tests.unit.test_receipt_ocr import photo

pytestmark = pytest.mark.integration


async def test_preview_replay_correction_and_isolation() -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = Shop(db)
            await shop.provision_user()
            fields = {"image": b64encode(photo()).decode(), "mime": "image/png"}
            key = str(uuid4())
            preview = await shop.run("USER", PreviewReceipt, key=key, **fields)
            assert preview["status"] == "previewed"
            assert await shop.run("USER", PreviewReceipt, key=key, **fields) == preview
            with pytest.raises(IdempotencyConflictError):
                await shop.run(
                    "USER", PreviewReceipt, key=key, image=fields["image"], mime="image/jpeg"
                )
            args = {
                "document_id": UUID(preview["document_id"]),
                "expected_version": 1,
                "total": 27000,
                "merchant": "Warung kopi",
            }
            corrected = await shop.run("USER", CorrectReceipt, **args)
            assert corrected["version"] == 2 and corrected["total"] == 27000
            with pytest.raises(ValueError):
                await shop.run("USER", CorrectReceipt, **args)
            with pytest.raises(ForbiddenError):
                await shop.run("member", CorrectReceipt, **args)
            other = Shop(db)
            await other.provision_user()
            with pytest.raises(ForbiddenError):
                await other.run("USER", CorrectReceipt, **args)
            assert (
                await db.scalar(
                    select(func.count())
                    .select_from(FinancialTransaction)
                    .where(FinancialTransaction.tenant_id == shop.tenant.id)
                )
                == 0
            )
    finally:
        await engine.dispose()
