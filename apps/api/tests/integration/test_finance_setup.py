from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.core.errors import ForbiddenError, IdempotencyConflictError
from oxii.modules.foundation.finance_setup import CreateFinancialAccount
from oxii.modules.foundation.models import FinancialAccount
from tests.integration.workspace_case import Shop

pytestmark = pytest.mark.integration


async def test_first_account_is_unique_per_business_and_replay_safe() -> None:
    engine = create_engine(get_settings())
    try:
        async with engine.connect() as connection:
            tx = await connection.begin()
            async with AsyncSession(connection, join_transaction_mode="create_savepoint") as db:
                first, other = Shop(db), Shop(db)
                await db.flush()
                await first.provision_user()
                await other.provision_user()
                key = str(uuid4())
                fields = {"code": "cash", "name": "Kas toko"}
                account = await first.run("USER", CreateFinancialAccount, key=key, **fields)
                assert await first.run("USER", CreateFinancialAccount, key=key, **fields) == account
                with pytest.raises(IdempotencyConflictError):
                    await first.run("USER", CreateFinancialAccount, key=key, code="A", name="A")
                with pytest.raises(ValueError):
                    await first.run("USER", CreateFinancialAccount, code="CASH", name="Kas lain")
                with pytest.raises(ForbiddenError):
                    await first.run("viewer", CreateFinancialAccount, code="B", name="Lain")
                second = await other.run("USER", CreateFinancialAccount, **fields)
                assert account["account_id"] != second["account_id"]
                rows = await db.scalars(
                    select(FinancialAccount).where(FinancialAccount.tenant_id == other.tenant.id)
                )
                assert rows.one().code == "CASH"
            await tx.rollback()
    finally:
        await engine.dispose()
