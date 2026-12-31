from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity
from oxii.modules.accounts.models import Tenant
from oxii.modules.settings_security.domain import ConsentPurpose
from oxii.modules.settings_security.ports import SqlConsentEnforcementGate
from oxii.modules.workspace.operations import Context, open_context


async def chat_context(db: AsyncSession, actor: Identity) -> Context:
    await db.execute(select(func.set_config("app.tenant_id", str(actor.tenant_id), True)))
    slug = await db.scalar(select(Tenant.slug).where(Tenant.id == actor.tenant_id))
    if not slug:
        raise ForbiddenError()
    ctx = await open_context(db, actor, slug)
    ctx.require("owner")
    return ctx


async def require_processing(ctx: Context) -> None:
    consent = await SqlConsentEnforcementGate().check_consent(
        ctx.db,
        tenant_id=ctx.actor.tenant_id,
        purpose=ConsentPurpose.OPTIONAL_AI_PROCESSING,
    )
    if not consent.allowed:
        raise ForbiddenError("Pemrosesan AI dinonaktifkan.")
