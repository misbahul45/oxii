import re
from uuid import UUID

from pydantic import Field
from sqlalchemy import select

from oxii.core.errors import ForbiddenError
from oxii.modules.foundation.models import Customer
from oxii.modules.workspace.operations import Command, Context, Data, WorkspaceInput

CODE_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9_-]{0,49}$"
PHONE_PATTERN = r"^\+?[0-9][0-9 -]{4,19}$"
EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class RegisterCustomer(Command):
    name: str = Field(min_length=1, max_length=200)
    code: str = Field(pattern=CODE_PATTERN)

    async def apply(self, ctx: Context) -> Data:
        ctx.require("owner", "USER")
        code = self.code.strip()
        name = self.name.strip()
        existing = await ctx.db.scalar(
            select(Customer).where(Customer.tenant_id == ctx.actor.tenant_id, Customer.code == code)
        )
        if existing is not None:
            raise ValueError("Customer code already in use")
        customer = Customer(tenant_id=ctx.actor.tenant_id, code=code, name=name)
        ctx.db.add(customer)
        await ctx.db.flush()
        await ctx.put(
            "customer",
            customer.id,
            {
                "customer_id": str(customer.id),
                "code": code,
                "name": name,
                "status": "active",
                "version": 1,
                "created_at": ctx.now.isoformat(),
            },
        )
        return {
            "customer_id": str(customer.id),
            "code": code,
            "name": name,
            "status": "active",
            "version": 1,
        }


class UpdateCustomerContactInput(WorkspaceInput):
    consent: bool
    expected_version: int = Field(ge=0)
    phone: str | None = Field(default=None, max_length=32)
    email: str | None = Field(default=None, max_length=200)
    contact_name: str | None = Field(default=None, max_length=200)


class UpdateCustomerContact(Command):
    customer_id: UUID
    consent: bool
    expected_version: int = Field(ge=0)
    phone: str | None = Field(default=None, max_length=32)
    email: str | None = Field(default=None, max_length=200)
    contact_name: str | None = Field(default=None, max_length=200)

    async def apply(self, ctx: Context) -> Data:
        ctx.require("owner", "USER")
        if not self.consent:
            raise ForbiddenError("Explicit consent is required to update a customer contact")
        profile = await ctx.get("customer", self.customer_id)
        previous = await ctx.lookup("customer_contact", self.customer_id)
        version = int(previous["version"]) if previous else 0
        if version != self.expected_version:
            raise ValueError("Contact has changed; reload and retry")
        phone = (self.phone or "").strip() or None
        email = (self.email or "").strip().lower() or None
        contact_name = (self.contact_name or "").strip() or None
        if phone is None and email is None and contact_name is None:
            raise ValueError("At least one contact field is required")
        if phone is not None and not re.fullmatch(PHONE_PATTERN, phone):
            raise ValueError("Phone contact is not valid")
        if email is not None and not re.fullmatch(EMAIL_PATTERN, email):
            raise ValueError("Email contact is not valid")
        for contact in await ctx.find("customer_contact"):
            if str(contact.get("customer_id")) == str(self.customer_id):
                continue
            if phone is not None and contact.get("phone") == phone:
                raise ValueError("Phone contact already used by another customer")
            if email is not None and str(contact.get("email") or "").lower() == email:
                raise ValueError("Email contact already used by another customer")
        prior = previous or {}
        current = {
            "phone": phone if phone is not None else prior.get("phone"),
            "email": email if email is not None else prior.get("email"),
            "contact_name": contact_name if contact_name is not None else prior.get("contact_name"),
        }
        previous_view = (
            None
            if previous is None
            else {key: previous.get(key) for key in ("phone", "email", "contact_name")}
        )
        new_version = version + 1
        await ctx.put(
            "customer_contact",
            self.customer_id,
            {
                "customer_id": str(self.customer_id),
                "code": profile.get("code"),
                **current,
                "version": new_version,
                "previous": previous_view,
                "updated_by": str(ctx.actor.user_id),
                "updated_at": ctx.now.isoformat(),
            },
        )
        return {
            "customer_id": str(self.customer_id),
            "status": "updated",
            "version": new_version,
            "contact": current,
            "previous": previous_view,
        }
