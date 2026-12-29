from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity
from oxii.modules.accounts.models import Tenant, User
from oxii.modules.auth.models import AuthSession


@dataclass(frozen=True, slots=True)
class Workspace:
    tenant_id: UUID
    workspace_slug: str
    membership_role: str
    membership_status: str


async def resolve_workspace(db: AsyncSession, actor: Identity, slug: str) -> Workspace:
    statement = (
        select(Tenant.id, Tenant.slug, User.role, User.status)
        .select_from(Tenant)
        .join(User, User.tenant_id == Tenant.id)
        .join(AuthSession, AuthSession.user_id == User.id)
        .where(
            Tenant.id == actor.tenant_id,
            Tenant.slug == slug,
            Tenant.status == "active",
            User.id == actor.user_id,
            User.status == "active",
            User.email_verified_at.is_not(None),
            AuthSession.id == actor.session_id,
            AuthSession.tenant_id == Tenant.id,
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > func.statement_timestamp(),
        )
    )
    row = (await db.execute(statement)).one_or_none()
    if row is None:
        raise ForbiddenError("Workspace access denied")
    return Workspace(*row)
