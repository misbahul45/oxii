from datetime import datetime
from uuid import UUID

from sqlalchemy import exists, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.errors import ForbiddenError, NotFoundError, UnauthorizedError
from oxii.core.security import Identity
from oxii.modules.accounts.models import Tenant, User
from oxii.modules.auth.models import AuthSession
from oxii.modules.billing.models import PlanRecord
from oxii.modules.billing.schemas import Plan, PlanRevision
from oxii.modules.workspaces.models import BusinessOwnership, WorkspaceMembership


async def require_admin(db: AsyncSession, actor: Identity, *, writing: bool = False) -> None:
    if actor.role != "ADMIN" or actor.session_id is None:
        raise ForbiddenError()
    statement = (
        select(User.id)
        .join(Tenant, User.tenant_id == Tenant.id)
        .join(AuthSession, AuthSession.user_id == User.id)
        .where(
            User.id == actor.user_id,
            User.role == "ADMIN",
            User.status == "active",
            User.email_verified_at.is_not(None),
            Tenant.id == actor.tenant_id,
            Tenant.status == "active",
            Tenant.slug == "oxii-platform-internal",
            AuthSession.tenant_id == Tenant.id,
            AuthSession.id == actor.session_id,
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > func.clock_timestamp(),
            ~exists().where(BusinessOwnership.owner_user_id == User.id),
            ~exists().where(BusinessOwnership.tenant_id == Tenant.id),
            ~exists().where(WorkspaceMembership.user_id == User.id),
        )
    )
    if writing:
        statement = statement.with_for_update(of=User)
    if await db.scalar(statement) is None:
        raise ForbiddenError()


async def lock_live_session(db: AsyncSession, actor: Identity) -> None:
    session_id = await db.scalar(
        select(AuthSession.id)
        .where(
            AuthSession.id == actor.session_id,
            AuthSession.user_id == actor.user_id,
            AuthSession.tenant_id == actor.tenant_id,
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > func.clock_timestamp(),
        )
        .with_for_update(read=True)
    )
    if session_id is None:
        raise UnauthorizedError("Session is no longer valid")


def revision(record: PlanRecord) -> PlanRevision:
    return PlanRevision(
        plan=Plan.model_validate(record.snapshot),
        version=record.version,
        recorded_at=record.recorded_at,
        actor_account_id=record.actor_account_id,
        reason=record.reason,
    )


async def latest(db: AsyncSession, plan_id: UUID) -> PlanRecord:
    base = select(PlanRecord).where(PlanRecord.plan_id == plan_id)
    if await db.scalar(base.where(PlanRecord.version == 1).with_for_update()) is None:
        raise NotFoundError()
    record = await db.scalar(base.order_by(PlanRecord.version.desc()).limit(1))
    if record is None:
        raise NotFoundError()
    return record


async def replay(db: AsyncSession, actor: UUID, key_hash: str) -> PlanRecord | None:
    return await db.scalar(
        select(PlanRecord).where(
            PlanRecord.actor_account_id == actor, PlanRecord.key_hash == key_hash
        )
    )


async def history(db: AsyncSession, plan_id: UUID, before: int | None) -> list[PlanRevision]:
    query = select(PlanRecord).where(PlanRecord.plan_id == plan_id)
    if before is not None:
        query = query.where(PlanRecord.version < before)
    rows = await db.scalars(query.order_by(PlanRecord.version.desc()).limit(20))
    return [revision(row) for row in rows]


async def catalog(db: AsyncSession, now: datetime) -> list[PlanRevision]:
    active = PlanRecord.effective_at <= now
    rows = await db.scalars(
        select(PlanRecord)
        .distinct(PlanRecord.plan_id, active)
        .order_by(PlanRecord.plan_id, active.desc(), PlanRecord.version.desc())
    )
    return [revision(row) for row in rows]
