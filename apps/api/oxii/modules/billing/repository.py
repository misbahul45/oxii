from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import exists, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.errors import ForbiddenError, NotFoundError, UnauthorizedError
from oxii.core.security import Identity
from oxii.modules.accounts.models import Tenant, User
from oxii.modules.auth.models import AuthSession
from oxii.modules.billing.models import (
    InvoiceRecord,
    PaymentRecord,
    PlanRecord,
    SubscriptionCommandRecord,
    SubscriptionRecord,
    UsageRecord,
    WebhookEventRecord,
)
from oxii.modules.billing.schemas import (
    ACTIVE_PERIOD_STATUSES,
    QUOTA_RIGHTS_STATUSES,
    Plan,
    PlanRevision,
)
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


async def require_business(db: AsyncSession, actor: Identity) -> UUID:
    if actor.role != "USER" or actor.session_id is None:
        raise ForbiddenError()
    business_id = await db.scalar(
        select(BusinessOwnership.tenant_id)
        .join(Tenant, BusinessOwnership.tenant_id == Tenant.id)
        .join(User, User.id == BusinessOwnership.owner_user_id)
        .join(AuthSession, AuthSession.user_id == User.id)
        .where(
            BusinessOwnership.owner_user_id == actor.user_id,
            BusinessOwnership.ownership_status == "verified",
            BusinessOwnership.tenant_id == actor.tenant_id,
            Tenant.id == actor.tenant_id,
            Tenant.status == "active",
            User.id == actor.user_id,
            User.role == "USER",
            User.tenant_id == actor.tenant_id,
            User.status == "active",
            User.email_verified_at.is_not(None),
            AuthSession.id == actor.session_id,
            AuthSession.tenant_id == actor.tenant_id,
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > func.clock_timestamp(),
        )
    )
    if business_id is None:
        raise ForbiddenError()
    await db.execute(select(func.set_config("app.tenant_id", str(business_id), True)))
    return business_id


async def command_history(db: AsyncSession, business_id: UUID) -> list[SubscriptionCommandRecord]:
    rows = await db.scalars(
        select(SubscriptionCommandRecord)
        .where(SubscriptionCommandRecord.business_id == business_id)
        .order_by(SubscriptionCommandRecord.recorded_at.desc())
        .limit(20)
    )
    return list(rows)


async def lock_business(db: AsyncSession, business_id: UUID) -> None:
    await db.execute(select(Tenant.id).where(Tenant.id == business_id).with_for_update())


async def current_subscription(
    db: AsyncSession, business_id: UUID, now: datetime, *, lock: bool = False
) -> SubscriptionRecord | None:
    statement = (
        select(SubscriptionRecord)
        .where(
            SubscriptionRecord.business_id == business_id,
            SubscriptionRecord.status.in_(ACTIVE_PERIOD_STATUSES),
            SubscriptionRecord.period_start <= now,
        )
        .order_by(SubscriptionRecord.period_start.desc())
        .limit(1)
    )
    if lock:
        statement = statement.with_for_update()
    return await db.scalar(statement)


async def scheduled_subscription(
    db: AsyncSession, business_id: UUID, now: datetime, *, lock: bool = False
) -> SubscriptionRecord | None:
    statement = (
        select(SubscriptionRecord)
        .where(
            SubscriptionRecord.business_id == business_id,
            SubscriptionRecord.status.in_(ACTIVE_PERIOD_STATUSES),
            SubscriptionRecord.period_start > now,
        )
        .order_by(SubscriptionRecord.period_start.desc())
        .limit(1)
    )
    if lock:
        statement = statement.with_for_update()
    return await db.scalar(statement)


async def rights_subscription(
    db: AsyncSession, business_id: UUID, now: datetime, *, lock: bool = False
) -> SubscriptionRecord | None:
    statement = (
        select(SubscriptionRecord)
        .where(
            SubscriptionRecord.business_id == business_id,
            SubscriptionRecord.status.in_(QUOTA_RIGHTS_STATUSES),
            SubscriptionRecord.period_start <= now,
            SubscriptionRecord.period_end > now,
        )
        .order_by(SubscriptionRecord.period_start.desc())
        .limit(1)
    )
    if lock:
        statement = statement.with_for_update()
    return await db.scalar(statement)


async def active_subscriptions(db: AsyncSession, business_id: UUID) -> list[SubscriptionRecord]:
    rows = await db.scalars(
        select(SubscriptionRecord)
        .where(
            SubscriptionRecord.business_id == business_id,
            SubscriptionRecord.status.in_(ACTIVE_PERIOD_STATUSES),
        )
        .order_by(SubscriptionRecord.period_start)
    )
    return list(rows)


async def latest_subscription(db: AsyncSession, business_id: UUID) -> SubscriptionRecord | None:
    return await db.scalar(
        select(SubscriptionRecord)
        .where(SubscriptionRecord.business_id == business_id)
        .order_by(SubscriptionRecord.period_start.desc(), SubscriptionRecord.created_at.desc())
        .limit(1)
    )


async def overlapping_active_subscriptions(
    db: AsyncSession,
    business_id: UUID,
    start: datetime,
    end: datetime,
    *,
    exclude_id: UUID | None = None,
) -> list[SubscriptionRecord]:
    statement = select(SubscriptionRecord).where(
        SubscriptionRecord.business_id == business_id,
        SubscriptionRecord.status.in_(ACTIVE_PERIOD_STATUSES),
        SubscriptionRecord.period_start < end,
        SubscriptionRecord.period_end > start,
    )
    if exclude_id is not None:
        statement = statement.where(SubscriptionRecord.id != exclude_id)
    rows = await db.scalars(statement)
    return list(rows)


async def subscription_by_id(
    db: AsyncSession, business_id: UUID, subscription_id: UUID, *, lock: bool = False
) -> SubscriptionRecord | None:
    statement = select(SubscriptionRecord).where(
        SubscriptionRecord.business_id == business_id,
        SubscriptionRecord.id == subscription_id,
    )
    if lock:
        statement = statement.with_for_update()
    return await db.scalar(statement)


async def subscription_replay(
    db: AsyncSession, actor: UUID, key_hash: str
) -> SubscriptionRecord | None:
    return await db.scalar(
        select(SubscriptionRecord).where(
            SubscriptionRecord.actor_account_id == actor,
            SubscriptionRecord.key_hash == key_hash,
        )
    )


async def plan_revision(db: AsyncSession, plan_id: UUID, version: int) -> PlanRecord:
    record = await db.scalar(
        select(PlanRecord).where(PlanRecord.plan_id == plan_id, PlanRecord.version == version)
    )
    if record is None:
        raise NotFoundError()
    return record


async def current_plan_revision(db: AsyncSession, plan_id: UUID, now: datetime) -> PlanRecord:
    record = await db.scalar(
        select(PlanRecord)
        .where(PlanRecord.plan_id == plan_id, PlanRecord.effective_at <= now)
        .order_by(PlanRecord.version.desc())
        .limit(1)
    )
    if record is None:
        raise NotFoundError()
    return record


async def current_plan_by_code(db: AsyncSession, code: str, now: datetime) -> PlanRecord:
    active = PlanRecord.effective_at <= now
    latest = (
        select(PlanRecord.plan_id, func.max(PlanRecord.version).label("latest_version"))
        .where(active)
        .group_by(PlanRecord.plan_id)
        .subquery()
    )
    record = await db.scalar(
        select(PlanRecord)
        .join(
            latest,
            (PlanRecord.plan_id == latest.c.plan_id)
            & (PlanRecord.version == latest.c.latest_version),
        )
        .where(PlanRecord.snapshot["code"].astext == code)
        .limit(1)
    )
    if record is None:
        raise NotFoundError()
    return record


async def usage_by_operation(
    db: AsyncSession, business_id: UUID, operation_id: str, *, lock: bool = False
) -> UsageRecord | None:
    statement = select(UsageRecord).where(
        UsageRecord.business_id == business_id,
        UsageRecord.operation_id == operation_id,
    )
    if lock:
        statement = statement.with_for_update()
    return await db.scalar(statement)


async def usage_by_reservation(
    db: AsyncSession, business_id: UUID, reservation_id: UUID, *, lock: bool = False
) -> UsageRecord | None:
    statement = select(UsageRecord).where(
        UsageRecord.business_id == business_id,
        UsageRecord.id == reservation_id,
    )
    if lock:
        statement = statement.with_for_update()
    return await db.scalar(statement)


async def usage_total(
    db: AsyncSession, business_id: UUID, metric_code: str, window_start: datetime
) -> int:
    total = await db.scalar(
        select(func.coalesce(func.sum(UsageRecord.quantity), 0)).where(
            UsageRecord.business_id == business_id,
            UsageRecord.metric_code == metric_code,
            UsageRecord.period_start == window_start,
            UsageRecord.status.in_(("RESERVED", "COMMITTED")),
        )
    )
    return int(total or 0)


async def usage_account_scope(
    db: AsyncSession, business_id: UUID, account_id: UUID
) -> tuple[bool, bool]:
    row = (
        await db.execute(
            select(User.tenant_id, User.status, Tenant.status)
            .join(Tenant, User.tenant_id == Tenant.id)
            .where(User.id == account_id)
        )
    ).one_or_none()
    if row is None:
        raise ForbiddenError()
    user_tenant_id, user_status, tenant_status = tuple(row)
    if user_tenant_id != business_id:
        raise ForbiddenError()
    return user_status == "active", tenant_status == "active"


async def invoice_replay(
    db: AsyncSession, business_id: UUID, key_hash: str
) -> InvoiceRecord | None:
    return await db.scalar(
        select(InvoiceRecord).where(
            InvoiceRecord.business_id == business_id,
            InvoiceRecord.key_hash == key_hash,
        )
    )


async def open_invoice_for_subscription(
    db: AsyncSession, business_id: UUID, subscription_id: UUID
) -> InvoiceRecord | None:
    return await db.scalar(
        select(InvoiceRecord).where(
            InvoiceRecord.business_id == business_id,
            InvoiceRecord.subscription_id == subscription_id,
            InvoiceRecord.status == "OPEN",
        )
    )


async def invoice_by_id(
    db: AsyncSession, business_id: UUID, invoice_id: UUID, *, lock: bool = False
) -> InvoiceRecord | None:
    statement = select(InvoiceRecord).where(
        InvoiceRecord.business_id == business_id,
        InvoiceRecord.id == invoice_id,
    )
    if lock:
        statement = statement.with_for_update()
    return await db.scalar(statement)


async def invoice_by_provider(
    db: AsyncSession, provider: str, provider_invoice_id: str, *, lock: bool = False
) -> InvoiceRecord | None:
    statement = select(InvoiceRecord).where(
        InvoiceRecord.provider == provider,
        InvoiceRecord.provider_invoice_id == provider_invoice_id,
    )
    if lock:
        statement = statement.with_for_update()
    return await db.scalar(statement)


async def list_invoices(
    db: AsyncSession, business_id: UUID, limit: int = 20
) -> list[InvoiceRecord]:
    rows = await db.scalars(
        select(InvoiceRecord)
        .where(InvoiceRecord.business_id == business_id)
        .order_by(InvoiceRecord.issued_at.desc(), InvoiceRecord.created_at.desc())
        .limit(limit)
    )
    return list(rows)


async def payments_for_invoice(db: AsyncSession, invoice_id: UUID) -> list[PaymentRecord]:
    rows = await db.scalars(
        select(PaymentRecord)
        .where(PaymentRecord.invoice_id == invoice_id)
        .order_by(PaymentRecord.recorded_at.desc())
    )
    return list(rows)


async def list_payments(
    db: AsyncSession, business_id: UUID, limit: int = 20
) -> list[PaymentRecord]:
    rows = await db.scalars(
        select(PaymentRecord)
        .where(PaymentRecord.business_id == business_id)
        .order_by(PaymentRecord.recorded_at.desc(), PaymentRecord.created_at.desc())
        .limit(limit)
    )
    return list(rows)


async def payment_by_event(db: AsyncSession, provider: str, event_id: str) -> PaymentRecord | None:
    return await db.scalar(
        select(PaymentRecord).where(
            PaymentRecord.provider == provider,
            PaymentRecord.event_id == event_id,
        )
    )


async def payment_by_provider_payment(
    db: AsyncSession, invoice_id: UUID, provider_payment_id: str
) -> PaymentRecord | None:
    return await db.scalar(
        select(PaymentRecord).where(
            PaymentRecord.invoice_id == invoice_id,
            PaymentRecord.provider_payment_id == provider_payment_id,
        )
    )


async def claim_webhook_event(
    db: AsyncSession,
    *,
    provider: str,
    event_id: str,
    event_type: str,
    payload_hash: str,
    received_at: datetime,
) -> WebhookEventRecord | None:
    result = await db.execute(
        pg_insert(WebhookEventRecord)
        .values(
            id=uuid4(),
            provider=provider,
            event_id=event_id,
            event_type=event_type,
            payload_hash=payload_hash,
            outcome="APPLIED",
            received_at=received_at,
            processed_at=received_at,
        )
        .on_conflict_do_nothing(index_elements=["provider", "event_id"])
        .returning(WebhookEventRecord)
    )
    return result.scalar_one_or_none()
