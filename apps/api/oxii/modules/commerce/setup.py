from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from oxii.modules.commerce.common import CommerceCommand
from oxii.modules.foundation.models import Branch, Customer, Supplier
from oxii.modules.workspace.operations import Context, Data


class SetupEntry(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    code: str = Field(min_length=1, max_length=200)
    name: str = Field(min_length=1, max_length=200)


class SetupCommerce(CommerceCommand):
    branches: list[SetupEntry] = Field(default_factory=list, max_length=50)
    suppliers: list[SetupEntry] = Field(default_factory=list, max_length=50)
    customers: list[SetupEntry] = Field(default_factory=list, max_length=50)

    async def apply(self, ctx: Context) -> Data:
        ctx = await self.verified_owner(ctx)
        tenant_id = ctx.actor.tenant_id
        existing_branches = {
            branch.code
            for branch in (
                await ctx.db.scalars(select(Branch).where(Branch.tenant_id == tenant_id))
            ).all()
        }
        created_branches = 0
        for entry in self.branches:
            if entry.code not in existing_branches:
                ctx.db.add(Branch(tenant_id=tenant_id, code=entry.code, name=entry.name))
                existing_branches.add(entry.code)
                created_branches += 1
        existing_suppliers = {
            supplier.code
            for supplier in (
                await ctx.db.scalars(select(Supplier).where(Supplier.tenant_id == tenant_id))
            ).all()
        }
        created_suppliers = 0
        for entry in self.suppliers:
            if entry.code not in existing_suppliers:
                ctx.db.add(Supplier(tenant_id=tenant_id, code=entry.code, name=entry.name))
                existing_suppliers.add(entry.code)
                created_suppliers += 1
        existing_customers = {
            customer.code
            for customer in (
                await ctx.db.scalars(select(Customer).where(Customer.tenant_id == tenant_id))
            ).all()
        }
        created_customers = 0
        for entry in self.customers:
            if entry.code not in existing_customers:
                ctx.db.add(Customer(tenant_id=tenant_id, code=entry.code, name=entry.name))
                existing_customers.add(entry.code)
                created_customers += 1
        await ctx.db.flush()
        branches = (
            await ctx.db.scalars(
                select(Branch).where(Branch.tenant_id == tenant_id).order_by(Branch.code)
            )
        ).all()
        suppliers = (
            await ctx.db.scalars(
                select(Supplier).where(Supplier.tenant_id == tenant_id).order_by(Supplier.code)
            )
        ).all()
        customers = (
            await ctx.db.scalars(
                select(Customer).where(Customer.tenant_id == tenant_id).order_by(Customer.code)
            )
        ).all()
        return {
            "created": {
                "branches": created_branches,
                "suppliers": created_suppliers,
                "customers": created_customers,
            },
            "branches": [
                {"id": str(branch.id), "code": branch.code, "name": branch.name}
                for branch in branches
            ],
            "suppliers": [
                {"id": str(supplier.id), "code": supplier.code, "name": supplier.name}
                for supplier in suppliers
            ],
            "customers": [
                {"id": str(customer.id), "code": customer.code, "name": customer.name}
                for customer in customers
            ],
        }
