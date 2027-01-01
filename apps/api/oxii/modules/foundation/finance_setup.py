from pydantic import Field
from sqlalchemy import func, select

from oxii.modules.foundation.models import FinancialAccount
from oxii.modules.workspace.operations import Command, Context, Data


class CreateFinancialAccount(Command):
    code: str = Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_-]{0,39}$")
    name: str = Field(min_length=1, max_length=200)

    async def apply(self, ctx: Context) -> Data:
        ctx.require("owner")
        code = self.code.upper()
        existing = await ctx.db.scalar(
            select(FinancialAccount.id).where(
                FinancialAccount.tenant_id == ctx.actor.tenant_id,
                func.upper(FinancialAccount.code) == code,
            )
        )
        if existing:
            raise ValueError("Kode rekening sudah digunakan.")
        account = FinancialAccount(tenant_id=ctx.actor.tenant_id, code=code, name=self.name)
        ctx.db.add(account)
        await ctx.db.flush()
        return {"account_id": str(account.id), "code": code, "name": self.name}
