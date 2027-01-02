from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import case, exists, func, not_, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from oxii.modules.accounts.models import Tenant, User
from oxii.modules.auth.models import (
    AuthEmailDelivery,
    AuthIdempotencyRecord,
    AuthRateLimitBucket,
    AuthSession,
    AuthToken,
)
from oxii.modules.workspaces.models import BusinessOwnership, WorkspaceMembership

PLATFORM_SLUG = "oxii-platform-internal"


async def platform_is_isolated(session: AsyncSession, tenant_id: uuid.UUID) -> bool:
    admins = select(User.id).where(User.tenant_id == tenant_id)
    conflict = await session.scalar(
        select(
            exists().where(User.tenant_id == tenant_id, User.role != "ADMIN")
            | exists().where(
                (WorkspaceMembership.tenant_id == tenant_id)
                | WorkspaceMembership.user_id.in_(admins)
            )
            | exists().where(
                (BusinessOwnership.tenant_id == tenant_id)
                | BusinessOwnership.owner_user_id.in_(admins)
            )
        )
    )
    return conflict is False


_RATE_LIMIT_UPSERT = text(
    """
    INSERT INTO auth_rate_limit_buckets (bucket, window_started_at, hits, expires_at)
    VALUES (:bucket, :now, 1, :expires_at)
    ON CONFLICT (bucket) DO UPDATE SET
        hits = CASE
            WHEN auth_rate_limit_buckets.window_started_at <= :window_start
            THEN 1 ELSE auth_rate_limit_buckets.hits + 1 END,
        window_started_at = CASE
            WHEN auth_rate_limit_buckets.window_started_at <= :window_start
            THEN :now ELSE auth_rate_limit_buckets.window_started_at END,
        expires_at = CASE
            WHEN auth_rate_limit_buckets.window_started_at <= :window_start
            THEN :expires_at ELSE auth_rate_limit_buckets.expires_at END
    RETURNING hits
    """
)


async def get_user_by_email(session: AsyncSession, email: str) -> User | None:
    result = await session.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()


async def get_active_user_with_active_tenant(
    session: AsyncSession, *, user_id: uuid.UUID, tenant_id: uuid.UUID | None = None
) -> User | None:
    conditions = [
        User.id == user_id,
        User.status == "active",
        Tenant.status == "active",
    ]
    if tenant_id is not None:
        conditions.append(User.tenant_id == tenant_id)
    stmt = select(User).join(Tenant, Tenant.id == User.tenant_id).where(*conditions)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def get_tenant_by_id(session: AsyncSession, tenant_id: uuid.UUID) -> Tenant | None:
    result = await session.execute(select(Tenant).where(Tenant.id == tenant_id))
    return result.scalar_one_or_none()


async def get_tenant_by_slug(session: AsyncSession, slug: str) -> Tenant | None:
    result = await session.execute(select(Tenant).where(Tenant.slug == slug))
    return result.scalar_one_or_none()


async def lock_user(session: AsyncSession, user_id: uuid.UUID) -> User | None:
    result = await session.execute(select(User).where(User.id == user_id).with_for_update())
    return result.scalar_one_or_none()


async def lock_tenant_by_id(session: AsyncSession, tenant_id: uuid.UUID) -> Tenant | None:
    result = await session.execute(select(Tenant).where(Tenant.id == tenant_id).with_for_update())
    return result.scalar_one_or_none()


async def get_membership(
    session: AsyncSession, *, user_id: uuid.UUID, tenant_id: uuid.UUID
) -> WorkspaceMembership | None:
    result = await session.execute(
        select(WorkspaceMembership).where(
            WorkspaceMembership.user_id == user_id,
            WorkspaceMembership.tenant_id == tenant_id,
        )
    )
    return result.scalar_one_or_none()


async def get_primary_active_membership(
    session: AsyncSession, user_id: uuid.UUID
) -> tuple[WorkspaceMembership, Tenant] | None:
    result = await session.execute(
        select(WorkspaceMembership, Tenant)
        .join(Tenant, Tenant.id == WorkspaceMembership.tenant_id)
        .where(
            WorkspaceMembership.user_id == user_id,
            WorkspaceMembership.status == "active",
            Tenant.status == "active",
        )
        .order_by(WorkspaceMembership.created_at.asc())
        .limit(1)
    )
    row = result.first()
    if row is None:
        return None
    return row[0], row[1]


async def has_any_membership(session: AsyncSession, user_id: uuid.UUID) -> bool:
    result = await session.scalar(
        select(WorkspaceMembership.id).where(WorkspaceMembership.user_id == user_id).limit(1)
    )
    return result is not None


async def list_active_owner_tenant_ids(session: AsyncSession, user: User) -> list[uuid.UUID]:
    rows = (
        await session.scalars(
            select(WorkspaceMembership.tenant_id)
            .join(Tenant, Tenant.id == WorkspaceMembership.tenant_id)
            .where(
                WorkspaceMembership.user_id == user.id,
                WorkspaceMembership.role.in_(("USER", "owner")),
                WorkspaceMembership.status == "active",
                Tenant.status == "active",
            )
        )
    ).all()
    tenant_ids = list(dict.fromkeys(rows))
    if user.role in {"USER", "owner"} and user.tenant_id not in tenant_ids:
        home_tenant = await get_tenant_by_id(session, user.tenant_id)
        if home_tenant is not None and home_tenant.status == "active":
            home_membership = await get_membership(
                session, user_id=user.id, tenant_id=user.tenant_id
            )
            if home_membership is None:
                tenant_ids.append(user.tenant_id)
    return sorted(tenant_ids, key=str)


async def count_active_owners(session: AsyncSession, tenant_id: uuid.UUID) -> int:
    member_owner = exists(
        select(WorkspaceMembership.id).where(
            WorkspaceMembership.tenant_id == tenant_id,
            WorkspaceMembership.user_id == User.id,
            WorkspaceMembership.role.in_(("USER", "owner")),
            WorkspaceMembership.status == "active",
        )
    )
    any_membership = exists(
        select(WorkspaceMembership.id).where(
            WorkspaceMembership.tenant_id == tenant_id,
            WorkspaceMembership.user_id == User.id,
        )
    )
    legacy_owner = (
        (User.tenant_id == tenant_id) & User.role.in_(("USER", "owner")) & (~any_membership)
    )
    total = await session.scalar(
        select(func.count(func.distinct(User.id)))
        .select_from(User)
        .where(User.status == "active", member_owner | legacy_owner)
    )
    return int(total or 0)


async def create_session(
    session: AsyncSession,
    *,
    session_id: uuid.UUID,
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
    expires_at: datetime,
) -> AuthSession:
    entry = AuthSession(
        id=session_id,
        tenant_id=tenant_id,
        user_id=user_id,
        expires_at=expires_at,
    )
    session.add(entry)
    await session.flush()
    return entry


async def get_live_session(session: AsyncSession, session_id: uuid.UUID) -> AuthSession | None:
    result = await session.execute(
        select(AuthSession).where(
            AuthSession.id == session_id,
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > func.now(),
        )
    )
    return result.scalar_one_or_none()


@dataclass(frozen=True, slots=True)
class LiveIdentity:
    session_id: uuid.UUID
    session_user_id: uuid.UUID
    session_tenant_id: uuid.UUID
    user_id: uuid.UUID
    user_tenant_id: uuid.UUID
    email: str
    user_role: str
    user_status: str
    email_verified_at: datetime | None
    tenant_slug: str
    tenant_status: str
    membership_role: str | None
    membership_status: str | None
    has_any_membership: bool
    platform_isolated: bool


async def get_live_identity(session: AsyncSession, session_id: uuid.UUID) -> LiveIdentity | None:
    any_membership = aliased(WorkspaceMembership)
    inner_user = aliased(User)
    inner_membership = aliased(WorkspaceMembership)
    inner_ownership = aliased(BusinessOwnership)
    platform_admins = select(User.id).where(User.tenant_id == Tenant.id).correlate(Tenant)
    platform_conflict = (
        exists()
        .where(inner_user.tenant_id == Tenant.id, inner_user.role != "ADMIN")
        .correlate(Tenant)
        | exists()
        .where(
            (inner_membership.tenant_id == Tenant.id)
            | inner_membership.user_id.in_(platform_admins)
        )
        .correlate(Tenant)
        | exists()
        .where(
            (inner_ownership.tenant_id == Tenant.id)
            | inner_ownership.owner_user_id.in_(platform_admins)
        )
        .correlate(Tenant)
    )
    stmt = (
        select(
            AuthSession.id.label("session_id"),
            AuthSession.user_id.label("session_user_id"),
            AuthSession.tenant_id.label("session_tenant_id"),
            User.id.label("user_id"),
            User.tenant_id.label("user_tenant_id"),
            User.email.label("email"),
            User.role.label("user_role"),
            User.status.label("user_status"),
            User.email_verified_at.label("email_verified_at"),
            Tenant.slug.label("tenant_slug"),
            Tenant.status.label("tenant_status"),
            WorkspaceMembership.role.label("membership_role"),
            WorkspaceMembership.status.label("membership_status"),
            exists()
            .where(any_membership.user_id == User.id)
            .correlate(User)
            .label("has_any_membership"),
            case((Tenant.slug == PLATFORM_SLUG, not_(platform_conflict)), else_=False).label(
                "platform_isolated"
            ),
        )
        .join(User, User.id == AuthSession.user_id)
        .join(Tenant, Tenant.id == User.tenant_id)
        .outerjoin(
            WorkspaceMembership,
            (WorkspaceMembership.user_id == User.id) & (WorkspaceMembership.tenant_id == Tenant.id),
        )
        .where(
            AuthSession.id == session_id,
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > func.now(),
        )
    )
    row = (await session.execute(stmt)).mappings().first()
    if row is None:
        return None
    return LiveIdentity(**dict(row))


async def get_session_record(
    session: AsyncSession, session_id: uuid.UUID, *, for_update: bool = False
) -> AuthSession | None:
    stmt = select(AuthSession).where(AuthSession.id == session_id)
    if for_update:
        stmt = stmt.with_for_update()
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def revoke_session(
    session: AsyncSession,
    *,
    session_id: uuid.UUID,
    reason: str,
    revoked_at: datetime,
) -> bool:
    record = (
        await session.execute(
            select(AuthSession).where(AuthSession.id == session_id).with_for_update()
        )
    ).scalar_one_or_none()
    if record is None or record.revoked_at is not None:
        return False
    record.revoked_at = revoked_at
    record.revoked_reason = reason
    await session.flush()
    return True


async def revoke_user_sessions(
    session: AsyncSession,
    *,
    user_id: uuid.UUID,
    reason: str,
    revoked_at: datetime,
) -> int:
    records = (
        (
            await session.execute(
                select(AuthSession)
                .where(AuthSession.user_id == user_id, AuthSession.revoked_at.is_(None))
                .with_for_update()
            )
        )
        .scalars()
        .all()
    )
    for record in records:
        record.revoked_at = revoked_at
        record.revoked_reason = reason
    if records:
        await session.flush()
    return len(records)


async def create_auth_token(
    session: AsyncSession,
    *,
    token_id: uuid.UUID,
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
    purpose: str,
    token_hash: str,
    expires_at: datetime,
) -> AuthToken:
    entry = AuthToken(
        id=token_id,
        tenant_id=tenant_id,
        user_id=user_id,
        purpose=purpose,
        token_hash=token_hash,
        expires_at=expires_at,
    )
    session.add(entry)
    await session.flush()
    return entry


async def get_token_by_hash(
    session: AsyncSession, *, token_hash: str, purpose: str, for_update: bool = False
) -> AuthToken | None:
    stmt = select(AuthToken).where(AuthToken.token_hash == token_hash, AuthToken.purpose == purpose)
    if for_update:
        stmt = stmt.with_for_update()
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def revoke_open_tokens(
    session: AsyncSession,
    *,
    user_id: uuid.UUID,
    purpose: str,
    revoked_at: datetime,
    keep_token_id: uuid.UUID | None = None,
) -> int:
    conditions = [
        AuthToken.user_id == user_id,
        AuthToken.purpose == purpose,
        AuthToken.consumed_at.is_(None),
        AuthToken.revoked_at.is_(None),
    ]
    if keep_token_id is not None:
        conditions.append(AuthToken.id != keep_token_id)
    tokens = (
        (await session.execute(select(AuthToken).where(*conditions).with_for_update()))
        .scalars()
        .all()
    )
    for token in tokens:
        token.revoked_at = revoked_at
    if tokens:
        await session.flush()
    return len(tokens)


async def create_delivery(
    session: AsyncSession,
    *,
    delivery_id: uuid.UUID,
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
    token_id: uuid.UUID,
    purpose: str,
    recipient: str,
    next_attempt_at: datetime,
) -> AuthEmailDelivery:
    entry = AuthEmailDelivery(
        id=delivery_id,
        tenant_id=tenant_id,
        user_id=user_id,
        token_id=token_id,
        purpose=purpose,
        recipient=recipient,
        next_attempt_at=next_attempt_at,
    )
    session.add(entry)
    await session.flush()
    return entry


async def get_delivery_for_update(
    session: AsyncSession, delivery_id: uuid.UUID
) -> AuthEmailDelivery | None:
    result = await session.execute(
        select(AuthEmailDelivery).where(AuthEmailDelivery.id == delivery_id).with_for_update()
    )
    return result.scalar_one_or_none()


async def list_due_deliveries(session: AsyncSession, *, limit: int) -> list[AuthEmailDelivery]:
    result = await session.execute(
        select(AuthEmailDelivery)
        .where(
            AuthEmailDelivery.status == "pending",
            AuthEmailDelivery.next_attempt_at <= func.now(),
        )
        .order_by(AuthEmailDelivery.next_attempt_at)
        .limit(limit)
    )
    return list(result.scalars().all())


async def get_idempotency_record(session: AsyncSession, key: str) -> AuthIdempotencyRecord | None:
    result = await session.execute(
        select(AuthIdempotencyRecord).where(AuthIdempotencyRecord.idempotency_key == key)
    )
    return result.scalar_one_or_none()


async def create_idempotency_record(
    session: AsyncSession,
    *,
    key: str,
    operation: str,
    request_hash: str,
    outcome: str,
    user_id: uuid.UUID | None,
    tenant_id: uuid.UUID | None,
    expires_at: datetime,
) -> AuthIdempotencyRecord:
    entry = AuthIdempotencyRecord(
        idempotency_key=key,
        operation=operation,
        request_hash=request_hash,
        outcome=outcome,
        user_id=user_id,
        tenant_id=tenant_id,
        expires_at=expires_at,
    )
    session.add(entry)
    await session.flush()
    return entry


async def consume_rate_limit_bucket(
    session: AsyncSession,
    *,
    bucket: str,
    window_seconds: int,
    now: datetime,
) -> int:
    result = await session.execute(
        _RATE_LIMIT_UPSERT,
        {
            "bucket": bucket,
            "now": now,
            "window_start": now - timedelta(seconds=window_seconds),
            "expires_at": now + timedelta(seconds=window_seconds),
        },
    )
    return int(result.scalar_one())


async def prune_expired_records(session: AsyncSession, *, limit: int) -> dict[str, int]:
    removed: dict[str, int] = {}
    for name, bucket_model, column in (
        ("auth_rate_limit_buckets", AuthRateLimitBucket, AuthRateLimitBucket.expires_at),
        ("auth_idempotency_records", AuthIdempotencyRecord, AuthIdempotencyRecord.expires_at),
        ("auth_tokens", AuthToken, AuthToken.expires_at),
    ):
        targets = (
            (await session.execute(select(bucket_model).where(column <= func.now()).limit(limit)))
            .scalars()
            .all()
        )
        for target in targets:
            await session.delete(target)
        removed[name] = len(targets)
    await session.flush()
    return removed
