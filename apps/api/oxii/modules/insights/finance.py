from datetime import date
from uuid import UUID

from pydantic import Field

from oxii.modules.analytics.metrics import CURRENCY
from oxii.modules.insights.repository import (
    account_balance,
    add_transaction,
    get_account,
    reference_posted,
)
from oxii.modules.workspace.operations import Command, Context, Data


class PostExpense(Command):
    account_id: UUID
    reference: str = Field(min_length=1, max_length=200)
    amount: int = Field(gt=0, strict=True)

    async def apply(self, ctx: Context) -> Data:
        ctx.require("owner")
        await get_account(ctx.db, ctx.actor.tenant_id, self.account_id)
        if await reference_posted(ctx.db, ctx.actor.tenant_id, self.reference):
            raise ValueError("Transaction reference already posted")
        transaction = await add_transaction(
            ctx.db,
            tenant_id=ctx.actor.tenant_id,
            account_id=self.account_id,
            reference=self.reference,
            amount=-self.amount,
        )
        balance = await account_balance(ctx.db, ctx.actor.tenant_id, self.account_id)
        return {
            "status": "posted",
            "transaction_id": str(transaction.id),
            "account_id": str(self.account_id),
            "reference": self.reference,
            "amount": -self.amount,
            "currency": CURRENCY,
            "balance_after": balance,
            "posted_at": ctx.now.isoformat(),
        }


class RecordIncome(Command):
    account_id: UUID
    reference: str = Field(min_length=1, max_length=200)
    amount: int = Field(gt=0, strict=True)
    effective_at: date
    category: str = Field(min_length=1, max_length=100)
    currency: str = Field(default="IDR", min_length=3, max_length=8)

    async def apply(self, ctx: Context) -> Data:
        ctx.require("owner")
        currency = self.currency.upper()
        if currency != CURRENCY:
            raise ValueError("Currency is not supported")
        await get_account(ctx.db, ctx.actor.tenant_id, self.account_id)
        if await reference_posted(ctx.db, ctx.actor.tenant_id, self.reference):
            raise ValueError("Transaction reference already posted")
        transaction = await add_transaction(
            ctx.db,
            tenant_id=ctx.actor.tenant_id,
            account_id=self.account_id,
            reference=self.reference,
            amount=self.amount,
        )
        entry: Data = {
            "entry_id": str(transaction.id),
            "status": "recorded",
            "account_id": str(self.account_id),
            "reference": self.reference,
            "amount": self.amount,
            "currency": currency,
            "effective_at": self.effective_at.isoformat(),
            "category": self.category,
            "recorded_at": ctx.now.isoformat(),
        }
        await ctx.put("finance_ledger", transaction.id, entry)
        return entry
