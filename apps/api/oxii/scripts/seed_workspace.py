import asyncio
import sys
from datetime import UTC, datetime
from uuid import NAMESPACE_URL, UUID, uuid5

from sqlalchemy import select
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.config import AppEnv, get_settings
from oxii.core.database import create_engine, create_session_factory
from oxii.core.security import Identity, hash_password
from oxii.modules.accounts.models import Tenant, User
from oxii.modules.actions.policy import SetPolicy
from oxii.modules.foundation.models import Customer, Order, OrderItem, Product, ProductPrice
from oxii.modules.knowledge.publish import Publish
from oxii.modules.workspace.operations import ConfigureWorkspace, Context

ROLES = ("owner", "manager", "approver", "operator", "analyst", "editor", "member")


async def seed_workspace(db: AsyncSession, slug: str, password_hash: str) -> UUID:
    key = uuid5(NAMESPACE_URL, f"oxii/local/{slug}")
    tenant = await db.scalar(select(Tenant).where(Tenant.slug == slug))
    if tenant is not None:
        if tenant.id != key:
            raise ValueError("Workspace name already in use")
        return key
    now = datetime.now(UTC)
    db.add(Tenant(id=key, slug=slug, name="OXII Local Lab"))
    await db.flush()
    for role in ROLES:
        db.add(
            User(
                id=uuid5(key, role),
                tenant_id=key,
                role=role,
                email=f"{role}@{slug}.local",
                email_verified_at=now,
                password_hash=password_hash,
            )
        )
    customer = Customer(tenant_id=key, code="BUYER", name="Pembeli demo")
    db.add(customer)
    for sku in ("COF-01", "COF-02"):
        db.add(Product(id=uuid5(key, sku), tenant_id=key, sku=sku, name="Kopi"))
    await db.flush()
    product = uuid5(key, "COF-01")
    db.add(
        ProductPrice(
            tenant_id=key,
            product_id=product,
            amount=18000,
            effective_at=datetime(2025, 12, 1, tzinfo=UTC),
        )
    )
    for day, amount in [(1, 30000), (2, 20000)]:
        order = Order(
            tenant_id=key,
            customer_id=customer.id,
            reference=f"LAB-{day}",
            status="fulfilled",
            fulfilled_at=datetime(2026, 1, day, 8, tzinfo=UTC),
        )
        db.add(order)
        await db.flush()
        db.add(
            OrderItem(
                tenant_id=key,
                order_id=order.id,
                product_id=product,
                quantity=1,
                unit_price=amount,
            )
        )
    owner = Identity(uuid5(key, "owner"), key, f"owner@{slug}.local", "owner")
    ctx = Context(db, owner, now)
    await ConfigureWorkspace(workspace_slug=slug, timezone="Asia/Jakarta").apply(ctx)
    await SetPolicy(workspace_slug=slug, threshold=50000, expected_version=0).apply(ctx)
    for subject, content in [
        ("retur", "Sertakan nomor pesanan dan bukti pembelian saat mengajukan retur."),
        ("format", "IDR"),
    ]:
        await Publish(
            workspace_slug=slug,
            document_id=uuid5(key, subject),
            subject=subject,
            content=content,
            version=1,
        ).apply(ctx)
    return key


async def main() -> None:
    settings = get_settings()
    url = make_url(settings.database_url)
    if settings.app_env != AppEnv.DEVELOPMENT or url.host != "postgres" or url.database != "oxii":
        raise RuntimeError("Workspace seed requires the local Docker database")
    password = sys.stdin.readline().rstrip("\n")
    if not password:
        raise ValueError("Supply the local password on stdin")
    engine = create_engine(settings)
    try:
        async with create_session_factory(engine).begin() as db:
            await seed_workspace(db, "oxii-lab", hash_password(password))
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
