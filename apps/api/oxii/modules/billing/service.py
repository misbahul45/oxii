import hashlib
from calendar import monthrange
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Literal
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.errors import (
    AppError,
    ConfigError,
    ErrorCode,
    IdempotencyConflictError,
    NotFoundError,
    VersionConflictError,
)
from oxii.core.security import Identity
from oxii.modules.billing import repository
from oxii.modules.billing.models import (
    PlanRecord,
    SubscriptionCommandRecord,
    SubscriptionRecord,
    UsageRecord,
)
from oxii.modules.billing.schemas import (
    QUOTA_RIGHTS_STATUSES,
    CalculatedRequest,
    CancelAtPeriodEnd,
    ConfirmedCommand,
    CurrentSubscription,
    FinishUsageRequest,
    LimitCheckRequest,
    LimitDecision,
    Plan,
    PlanCatalog,
    PlanChange,
    PlanEntitlement,
    PlanEntry,
    PlanHistory,
    PlanRevision,
    QuotaOverview,
    QuotaView,
    ReservationView,
    StartTrial,
    SubscriptionActivity,
    SubscriptionInput,
    SubscriptionOffer,
    SubscriptionOverview,
    SubscriptionResult,
    SubscriptionView,
    UsageRecordView,
    UsageRequest,
)
from oxii.modules.orchestration.usage import Reservation, UsageOperation


def revise(plan: Plan, change: PlanChange, now: datetime) -> Plan:
    if change.effective_at is not None and change.effective_at <= now:
        raise AppError(ErrorCode.VALIDATION_ERROR, "Choose a future activation time", 422)
    edits = {edit.pair: edit for edit in change.entitlement_changes or []}
    rights = [edits.pop(item.pair, item) for item in plan.entitlements]
    if edits:
        raise AppError(ErrorCode.VALIDATION_ERROR, "Unknown feature or metric", 422)
    price = change.price or plan.price
    if (plan.code == "TRIAL") != (price.amount == "0"):
        raise AppError(ErrorCode.VALIDATION_ERROR, "Only the trial plan must be free", 422)
    if price == plan.price and rights == plan.entitlements:
        raise AppError(ErrorCode.VALIDATION_ERROR, "No changes to save", 422)
    return plan.model_copy(
        update={"price": price, "entitlements": rights, "effective_at": change.effective_at or now}
    )


class PlanService:
    def __init__(self, factory: async_sessionmaker[AsyncSession], actor: Identity) -> None:
        self.factory = factory
        self.actor = actor

    async def catalog(self) -> PlanCatalog:
        async with self.factory.begin() as db:
            await repository.require_admin(db, self.actor)
            now = datetime.now(UTC)
            rows = await repository.catalog(db, now)
            scheduled = {r.plan.plan_id: r for r in rows if r.plan.effective_at > now}
            return PlanCatalog(
                items=[
                    PlanEntry(current=r, scheduled=scheduled.get(r.plan.plan_id))
                    for r in rows
                    if r.plan.effective_at <= now
                ]
            )

    async def history(self, plan_id: UUID, before: int | None) -> PlanHistory:
        async with self.factory.begin() as db:
            await repository.require_admin(db, self.actor)
            return PlanHistory(items=await repository.history(db, plan_id, before))

    async def submit(self, change: PlanChange, key: str, request_id: str) -> PlanRevision:
        key_hash = hashlib.sha256(key.encode()).hexdigest()
        request_hash = hashlib.sha256(change.model_dump_json().encode()).hexdigest()
        async with self.factory.begin() as db:
            await repository.require_admin(db, self.actor, writing=True)
            saved = await repository.replay(db, self.actor.user_id, key_hash)
            if saved:
                await repository.lock_live_session(db, self.actor)
                if saved.request_hash != request_hash:
                    raise IdempotencyConflictError()
                return repository.revision(saved)
            latest = await repository.latest(db, change.plan_id)
            await repository.lock_live_session(db, self.actor)
            now = datetime.now(UTC)
            if latest.version != change.expected_version:
                raise VersionConflictError(f"Reload the plan at version {latest.version}")
            if latest.effective_at > now:
                raise VersionConflictError("A revision is already scheduled")
            plan = revise(Plan.model_validate(latest.snapshot), change, now)
            record = PlanRecord(
                plan_id=plan.plan_id,
                version=latest.version + 1,
                recorded_at=now,
                effective_at=plan.effective_at,
                actor_account_id=self.actor.user_id,
                reason=change.reason.strip(),
                request_id=request_id,
                key_hash=key_hash,
                request_hash=request_hash,
                snapshot=plan.model_dump(mode="json"),
            )
            db.add(record)
            return repository.revision(record)


SUBSCRIPTION_TRANSITIONS: dict[str, frozenset[str]] = {
    "TRIALING": frozenset({"CANCELED", "EXPIRED"}),
    "PENDING_PAYMENT": frozenset({"ACTIVE", "PAST_DUE", "CANCELED", "EXPIRED"}),
    "ACTIVE": frozenset({"PAST_DUE", "CANCELED", "EXPIRED"}),
    "PAST_DUE": frozenset({"ACTIVE", "CANCELED", "EXPIRED"}),
    "CANCELED": frozenset({"EXPIRED"}),
    "EXPIRED": frozenset(),
}


def can_transition(current: str, target: str) -> bool:
    return target in SUBSCRIPTION_TRANSITIONS.get(current, frozenset())


def overlaps(start_a: datetime, end_a: datetime, start_b: datetime, end_b: datetime) -> bool:
    return start_a < end_b and start_b < end_a


def month_window(now: datetime) -> tuple[datetime, datetime]:
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("The reset window requires an aware timestamp")
    moment = now.astimezone(UTC)
    start = moment.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    if start.month == 12:
        return start, start.replace(year=start.year + 1, month=1)
    return start, start.replace(month=start.month + 1)


def add_months(moment: datetime, months: int) -> datetime:
    total = moment.year * 12 + (moment.month - 1) + months
    year, month_index = divmod(total, 12)
    month = month_index + 1
    day = min(moment.day, monthrange(year, month)[1])
    return moment.replace(year=year, month=month, day=day)


def metering_window(
    entitlement: PlanEntitlement, period_start: datetime, period_end: datetime, now: datetime
) -> tuple[datetime, datetime] | None:
    if entitlement.reset_policy == "MONTHLY":
        return month_window(now)
    if entitlement.quota_limit is None or entitlement.reset_policy == "BILLING_PERIOD":
        return period_start, period_end
    return None


def remaining(limit: int | None, used: int) -> int | None:
    if limit is None:
        return None
    return max(0, limit - used)


def entitlement_for_metric(plan: Plan, metric_code: str) -> PlanEntitlement | None:
    for entitlement in plan.entitlements:
        if entitlement.metric_code == metric_code:
            return entitlement
    return None


async def quota_views(
    db: AsyncSession,
    business_id: UUID,
    row: SubscriptionRecord,
    plan: Plan,
    now: datetime,
) -> list[QuotaView]:
    views: list[QuotaView] = []
    for entitlement in plan.entitlements:
        if entitlement.metric_code is None or not entitlement.enabled:
            continue
        window = metering_window(entitlement, row.period_start, row.period_end, now)
        if window is None:
            continue
        used = await repository.usage_total(db, business_id, entitlement.metric_code, window[0])
        limit = int(entitlement.quota_limit) if entitlement.quota_limit else None
        views.append(
            QuotaView(
                metric_code=entitlement.metric_code,
                used=used,
                limit=limit,
                remaining=remaining(limit, used),
                window_start=window[0],
                window_end=window[1],
            )
        )
    return views


def subscription_view(record: SubscriptionRecord) -> SubscriptionView:
    return SubscriptionView(
        subscription_id=record.id,
        status=record.status,
        plan_id=record.plan_id,
        plan_version=record.plan_version,
        version=record.version,
        period_start=record.period_start,
        period_end=record.period_end,
        reason=record.reason,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


async def ensure_trial(
    db: AsyncSession,
    business_id: UUID,
    now: datetime,
    *,
    actor_account_id: UUID | None = None,
    key_hash: str | None = None,
    request_hash: str | None = None,
    request_id: str = "system-provisioning",
    reason: str = "Trial provisioned",
) -> SubscriptionRecord:
    latest = await repository.latest_subscription(db, business_id)
    if latest is not None:
        return latest
    trial = await repository.current_plan_by_code(db, "TRIAL", now)
    plan = Plan.model_validate(trial.snapshot)
    if plan.status != "ACTIVE" or plan.price.amount != "0" or plan.trial_duration_days < 1:
        raise ConfigError("The trial plan has no trial duration")
    period_end = now + timedelta(days=plan.trial_duration_days)
    conflicts = await repository.overlapping_active_subscriptions(db, business_id, now, period_end)
    if conflicts:
        raise VersionConflictError("The subscription period overlaps an active period")
    record = SubscriptionRecord(
        id=uuid4(),
        business_id=business_id,
        plan_id=plan.plan_id,
        plan_version=trial.version,
        status="TRIALING",
        version=1,
        period_start=now,
        period_end=period_end,
        actor_account_id=actor_account_id,
        reason=reason,
        request_id=request_id,
        key_hash=key_hash,
        request_hash=request_hash,
    )
    db.add(record)
    return record


async def ensure_trial_for_business(
    factory: async_sessionmaker[AsyncSession], business_id: UUID
) -> SubscriptionRecord:
    async with factory.begin() as db:
        now = datetime.now(UTC)
        await repository.lock_business(db, business_id)
        return await ensure_trial(db, business_id, now)


async def _transition(
    db: AsyncSession,
    business_id: UUID,
    subscription_id: UUID,
    expected_version: int,
    target: str,
    reason: str,
    *,
    period_must_be_current: bool = False,
    period_must_have_ended: bool = False,
) -> SubscriptionRecord:
    await repository.lock_business(db, business_id)
    row = await repository.subscription_by_id(db, business_id, subscription_id, lock=True)
    if row is None:
        raise NotFoundError()
    now = datetime.now(UTC)
    if row.status == target:
        return row
    if not can_transition(row.status, target):
        raise VersionConflictError(f"The subscription cannot move from {row.status} to {target}")
    if row.status == "PENDING_PAYMENT" and target in ("PAST_DUE", "CANCELED"):
        raise VersionConflictError("An unpaid checkout cannot retain paid access")
    if row.version != expected_version:
        raise VersionConflictError(f"Reload the subscription at version {row.version}")
    if period_must_be_current and row.period_end <= now:
        raise VersionConflictError("The paid period has already ended")
    if period_must_have_ended and row.period_end > now:
        raise VersionConflictError("The period has not ended yet")
    row.status = target
    row.version += 1
    row.reason = reason
    return row


async def _apply_transition(
    db: AsyncSession,
    business_id: UUID,
    subscription_id: UUID,
    expected_version: int,
    target: str,
    reason: str,
    *,
    period_must_be_current: bool = False,
    period_must_have_ended: bool = False,
) -> SubscriptionRecord:
    return await _transition(
        db,
        business_id,
        subscription_id,
        expected_version,
        target,
        reason,
        period_must_be_current=period_must_be_current,
        period_must_have_ended=period_must_have_ended,
    )


async def verify_payment(
    factory: async_sessionmaker[AsyncSession],
    business_id: UUID,
    subscription_id: UUID,
    expected_version: int,
) -> SubscriptionRecord:
    async with factory.begin() as db:
        return await _apply_transition(
            db,
            business_id,
            subscription_id,
            expected_version,
            "ACTIVE",
            "Payment verified",
            period_must_be_current=True,
        )


async def fail_payment(
    factory: async_sessionmaker[AsyncSession],
    business_id: UUID,
    subscription_id: UUID,
    expected_version: int,
) -> SubscriptionRecord:
    async with factory.begin() as db:
        return await _apply_transition(
            db, business_id, subscription_id, expected_version, "PAST_DUE", "Payment failed"
        )


async def recover_payment(
    factory: async_sessionmaker[AsyncSession],
    business_id: UUID,
    subscription_id: UUID,
    expected_version: int,
) -> SubscriptionRecord:
    async with factory.begin() as db:
        return await _apply_transition(
            db,
            business_id,
            subscription_id,
            expected_version,
            "ACTIVE",
            "Payment recovered",
            period_must_be_current=True,
        )


async def cancel_subscription(
    factory: async_sessionmaker[AsyncSession],
    business_id: UUID,
    subscription_id: UUID,
    expected_version: int,
) -> SubscriptionRecord:
    async with factory.begin() as db:
        return await _apply_transition(
            db, business_id, subscription_id, expected_version, "CANCELED", "Cancellation"
        )


async def expire_subscription(
    factory: async_sessionmaker[AsyncSession],
    business_id: UUID,
    subscription_id: UUID,
    expected_version: int,
) -> SubscriptionRecord:
    async with factory.begin() as db:
        return await _apply_transition(
            db,
            business_id,
            subscription_id,
            expected_version,
            "EXPIRED",
            "The period ended",
            period_must_have_ended=True,
        )


class SubscriptionService:
    def __init__(self, factory: async_sessionmaker[AsyncSession], actor: Identity) -> None:
        self.factory = factory
        self.actor = actor

    async def _live_result(
        self, db: AsyncSession, business_id: UUID, now: datetime
    ) -> SubscriptionResult:
        current = await repository.current_subscription(db, business_id, now)
        row = current
        if row is None:
            row = await repository.latest_subscription(db, business_id)
        if row is None:
            raise NotFoundError()
        scheduled = await repository.scheduled_subscription(db, business_id, now)
        return SubscriptionResult(
            subscription=subscription_view(row),
            scheduled=subscription_view(scheduled) if scheduled is not None else None,
        )

    async def current(self) -> CurrentSubscription:
        async with self.factory.begin() as db:
            business_id = await repository.require_business(db, self.actor)
            now = datetime.now(UTC)
            row = await repository.current_subscription(db, business_id, now)
            if row is None:
                raise NotFoundError()
            return await self._details(db, row, now)

    async def _details(
        self, db: AsyncSession, row: SubscriptionRecord, now: datetime
    ) -> CurrentSubscription:
        plan = await self._plan_for(db, row)
        scheduled = await repository.scheduled_subscription(db, row.business_id, now)
        view = subscription_view(row)
        if row.period_end <= now:
            view = view.model_copy(update={"status": "EXPIRED"})
        quota = (
            await self._quota_views(db, row.business_id, row, plan, now)
            if view.status in QUOTA_RIGHTS_STATUSES
            else []
        )
        return CurrentSubscription(
            subscription=view,
            plan=plan,
            quota=quota,
            scheduled=subscription_view(scheduled) if scheduled is not None else None,
        )

    async def overview(self) -> SubscriptionOverview:
        async with self.factory.begin() as db:
            business_id = await repository.require_business(db, self.actor)
            await repository.lock_business(db, business_id)
            await repository.lock_live_session(db, self.actor)
            await repository.require_business(db, self.actor)
            now = datetime.now(UTC)
            row = await repository.current_subscription(db, business_id, now)
            if row is None:
                row = await repository.latest_subscription(db, business_id)
            history = []
            for entry in await repository.command_history(db, business_id):
                result = SubscriptionResult.model_validate(entry.response)
                target = (
                    result.scheduled
                    if entry.action == "CHANGE_PLAN" and result.scheduled
                    else result.subscription
                )
                history.append(
                    SubscriptionActivity(
                        action=entry.action,
                        recorded_at=entry.recorded_at,
                        plan_id=target.plan_id,
                        plan_version=target.plan_version,
                        status=target.status,
                    )
                )
            return SubscriptionOverview(
                current=await self._details(db, row, now) if row else None,
                cancel_at_period_end=bool(
                    row and row.cancel_at_period_end and row.period_end > now
                ),
                plans=[
                    SubscriptionOffer(plan=r.plan, version=r.version)
                    for r in await repository.catalog(db, now)
                    if r.plan.effective_at <= now and r.plan.status == "ACTIVE"
                ],
                history=history,
            )

    async def _plan_for(self, db: AsyncSession, row: SubscriptionRecord) -> Plan:
        record = await repository.plan_revision(db, row.plan_id, row.plan_version)
        return Plan.model_validate(record.snapshot)

    async def _quota_views(
        self,
        db: AsyncSession,
        business_id: UUID,
        row: SubscriptionRecord,
        plan: Plan,
        now: datetime,
    ) -> list[QuotaView]:
        return await quota_views(db, business_id, row, plan, now)

    async def submit(
        self, request: SubscriptionInput, key: str, request_id: str
    ) -> SubscriptionResult:
        if isinstance(request, ConfirmedCommand):
            try:
                key = str(UUID(key))
            except ValueError as exc:
                raise AppError(
                    ErrorCode.VALIDATION_ERROR, "Use a UUID idempotency key", 422
                ) from exc
        key_hash = hashlib.sha256(key.encode()).hexdigest()
        request_hash = hashlib.sha256(request.model_dump_json().encode()).hexdigest()
        async with self.factory.begin() as db:
            business_id = await repository.require_business(db, self.actor)
            await repository.lock_business(db, business_id)
            await repository.lock_live_session(db, self.actor)
            await repository.require_business(db, self.actor)
            receipt = await db.get(
                SubscriptionCommandRecord, (business_id, self.actor.user_id, key_hash)
            )
            if receipt:
                if receipt.request_hash != request_hash:
                    raise IdempotencyConflictError()
                return SubscriptionResult.model_validate(receipt.response)
            saved = await repository.subscription_replay(db, self.actor.user_id, key_hash)
            if saved is not None:
                if saved.business_id != business_id or saved.request_hash != request_hash:
                    raise IdempotencyConflictError()
                now = datetime.now(UTC)
                return await self._live_result(db, business_id, now)
            now = datetime.now(UTC)
            current = await repository.current_subscription(db, business_id, now, lock=True)
            scheduled = await repository.scheduled_subscription(db, business_id, now)
            if isinstance(request, CancelAtPeriodEnd):
                if (
                    not current
                    or current.status not in ("TRIALING", "ACTIVE")
                    or current.version != request.expected_version
                    or current.period_end <= now
                    or current.cancel_at_period_end
                    or scheduled
                ):
                    raise VersionConflictError("Reload the subscription before canceling")
                current.cancel_at_period_end = True
                current.version += 1
                current.reason = "Cancellation at period end"
                action: str = request.action
            elif isinstance(request, StartTrial) or request.plan_id is None:
                if await repository.latest_subscription(db, business_id):
                    if isinstance(request, StartTrial):
                        raise VersionConflictError("The trial has already been used")
                    return await self._live_result(db, business_id, now)
                action = "START_TRIAL"
                await ensure_trial(
                    db,
                    business_id,
                    now,
                    actor_account_id=self.actor.user_id,
                    key_hash=key_hash,
                    request_hash=request_hash,
                    request_id=request_id,
                    reason="Trial started",
                )
            else:
                action = "CHANGE_PLAN"
                plan_id = request.plan_id
                plan_version = request.plan_version
                expected_version = request.expected_version
                if plan_version is None or expected_version is None:
                    raise AppError(
                        ErrorCode.VALIDATION_ERROR,
                        "Provide plan_id, plan_version and expected_version together",
                        422,
                    )
                if current is None:
                    current = await repository.latest_subscription(db, business_id)
                if current is None:
                    raise AppError(
                        ErrorCode.VALIDATION_ERROR, "The business has no subscription", 422
                    )
                if current.version != expected_version or (
                    current.cancel_at_period_end and current.period_end > now
                ):
                    raise VersionConflictError(
                        f"Reload the subscription at version {current.version}"
                    )
                latest = await repository.current_plan_revision(db, plan_id, now)
                if latest.version != plan_version:
                    raise VersionConflictError(f"Reload the plan at version {latest.version}")
                plan = Plan.model_validate(latest.snapshot)
                if plan.code == "TRIAL":
                    raise AppError(ErrorCode.VALIDATION_ERROR, "Choose a paid plan", 422)
                if plan.status != "ACTIVE":
                    raise AppError(ErrorCode.VALIDATION_ERROR, "Choose an active plan", 422)
                months = 12 if plan.billing_interval == "YEARLY" else 1
                if scheduled is not None:
                    raise VersionConflictError("A plan change is already scheduled")
                if current.status == "TRIALING" or current.period_end <= now:
                    period_start = now
                    reason = f"Checkout to {plan.code}"
                    current.status = "EXPIRED"
                    current.period_end = min(current.period_end, now)
                    current.version += 1
                    current.reason = reason
                    await db.flush()
                elif current.status in ("ACTIVE", "PAST_DUE"):
                    period_start = current.period_end
                    reason = f"Plan change to {plan.code}"
                else:
                    raise VersionConflictError(f"The subscription is {current.status}")
                period_end = add_months(period_start, months)
                if await repository.overlapping_active_subscriptions(
                    db, business_id, period_start, period_end
                ):
                    raise VersionConflictError("The subscription period overlaps an active period")
                db.add(
                    SubscriptionRecord(
                        id=uuid4(),
                        business_id=business_id,
                        plan_id=plan.plan_id,
                        plan_version=plan_version,
                        status="PENDING_PAYMENT",
                        version=1,
                        period_start=period_start,
                        period_end=period_end,
                        actor_account_id=self.actor.user_id,
                        reason=reason,
                        request_id=request_id,
                        key_hash=key_hash,
                        request_hash=request_hash,
                    )
                )
            result = await self._live_result(db, business_id, now)
            db.add(
                SubscriptionCommandRecord(
                    business_id=business_id,
                    actor_account_id=self.actor.user_id,
                    action=action,
                    request_id=request_id,
                    key_hash=key_hash,
                    request_hash=request_hash,
                    recorded_at=now,
                    response=result.model_dump(mode="json"),
                )
            )
            return result


@dataclass(frozen=True, slots=True)
class ReserveOutcome:
    reservation: Reservation
    reason: str
    quota: QuotaView | None


def _rejected(operation: UsageOperation, reason: str, quota: QuotaView | None) -> ReserveOutcome:
    return ReserveOutcome(Reservation(operation, uuid4(), "REJECTED"), reason, quota)


async def _reserve(
    db: AsyncSession, operation: UsageOperation, *, request_hash: str | None = None
) -> ReserveOutcome:
    now = datetime.now(UTC)
    rights = await repository.rights_subscription(db, operation.business_id, now, lock=True)
    existing = await repository.usage_by_operation(
        db, operation.business_id, operation.operation_id
    )
    if existing is not None:
        if request_hash is not None and existing.request_hash != request_hash:
            raise IdempotencyConflictError()
        return ReserveOutcome(Reservation(operation, existing.id, "DUPLICATE"), "", None)
    if rights is None:
        return _rejected(operation, "NO_ACTIVE_SUBSCRIPTION", None)
    user_active, tenant_active = await repository.usage_account_scope(
        db, operation.business_id, operation.account_id
    )
    if not user_active or not tenant_active:
        return _rejected(operation, "NO_ACTIVE_SUBSCRIPTION", None)
    plan = Plan.model_validate(
        (await repository.plan_revision(db, rights.plan_id, rights.plan_version)).snapshot
    )
    entitlement = entitlement_for_metric(plan, operation.metric_code)
    if entitlement is None or not entitlement.enabled:
        return _rejected(operation, "ENTITLEMENT_DISABLED", None)
    window = metering_window(entitlement, rights.period_start, rights.period_end, now)
    if window is None:
        return _rejected(operation, "UNSUPPORTED_RESET_POLICY", None)
    used = await repository.usage_total(db, operation.business_id, operation.metric_code, window[0])
    limit = int(entitlement.quota_limit) if entitlement.quota_limit else None
    quota = QuotaView(
        metric_code=operation.metric_code,
        used=used,
        limit=limit,
        remaining=remaining(limit, used),
        window_start=window[0],
        window_end=window[1],
    )
    if limit is not None and used + operation.quantity > limit:
        return _rejected(operation, "QUOTA_EXHAUSTED", quota)
    record = UsageRecord(
        id=uuid4(),
        business_id=operation.business_id,
        account_id=operation.account_id,
        metric_code=operation.metric_code,
        operation_id=operation.operation_id,
        quantity=operation.quantity,
        status="RESERVED",
        period_start=window[0],
        request_hash=request_hash,
    )
    db.add(record)
    booked = QuotaView(
        metric_code=operation.metric_code,
        used=used + operation.quantity,
        limit=limit,
        remaining=remaining(limit, used + operation.quantity),
        window_start=window[0],
        window_end=window[1],
    )
    return ReserveOutcome(Reservation(operation, record.id, "RESERVED"), "", booked)


async def reserve_operation(
    factory: async_sessionmaker[AsyncSession],
    operation: UsageOperation,
    *,
    request_hash: str | None = None,
) -> ReserveOutcome:
    if operation.quantity < 1:
        return _rejected(operation, "INVALID_QUANTITY", None)
    if not operation.operation_id or len(operation.operation_id) > 200:
        raise AppError(
            ErrorCode.VALIDATION_ERROR, "The operation id must be 1 to 200 characters", 422
        )
    async with factory.begin() as db:
        return await _reserve(db, operation, request_hash=request_hash)


def _apply_finish(record: UsageRecord, outcome: Literal["COMMITTED", "FAILED"]) -> bool:
    if record.status != "RESERVED":
        return record.status == outcome
    record.status = outcome
    return True


async def finish_operation(
    factory: async_sessionmaker[AsyncSession],
    reservation: Reservation,
    outcome: Literal["COMMITTED", "FAILED"],
) -> bool:
    operation = reservation.operation
    async with factory.begin() as db:
        record = await repository.usage_by_reservation(
            db, operation.business_id, reservation.reservation_id, lock=True
        )
        if (
            record is None
            or record.operation_id != operation.operation_id
            or record.metric_code != operation.metric_code
            or record.quantity != operation.quantity
            or record.account_id != operation.account_id
        ):
            return False
        return _apply_finish(record, outcome)


class UsageMeter:
    def __init__(self, factory: async_sessionmaker[AsyncSession]) -> None:
        self.factory = factory

    async def reserve(self, operation: UsageOperation) -> Reservation:
        outcome = await reserve_operation(self.factory, operation)
        return outcome.reservation

    async def finish(
        self, reservation: Reservation, outcome: Literal["COMMITTED", "FAILED"]
    ) -> bool:
        return await finish_operation(self.factory, reservation, outcome)


class UsageService:
    def __init__(self, factory: async_sessionmaker[AsyncSession], actor: Identity) -> None:
        self.factory = factory
        self.actor = actor

    async def submit(self, request: UsageRequest, key: str, request_id: str) -> ReservationView:
        request_hash = hashlib.sha256(request.model_dump_json().encode()).hexdigest()
        async with self.factory.begin() as db:
            business_id = await repository.require_business(db, self.actor)
            operation = UsageOperation(
                business_id=business_id,
                account_id=self.actor.user_id,
                operation_id=key,
                correlation_id=request_id,
                metric_code=request.metric_code,
                quantity=request.quantity,
            )
            outcome = await _reserve(db, operation, request_hash=request_hash)
        return ReservationView(
            reservation_id=outcome.reservation.reservation_id,
            status=outcome.reservation.status,
            reason=outcome.reason,
            operation_id=operation.operation_id,
            metric_code=operation.metric_code,
            quantity=operation.quantity,
            quota=outcome.quota,
        )

    async def finish(self, reservation_id: UUID, request: FinishUsageRequest) -> UsageRecordView:
        async with self.factory.begin() as db:
            business_id = await repository.require_business(db, self.actor)
            record = await repository.usage_by_reservation(
                db, business_id, reservation_id, lock=True
            )
            if record is None:
                raise NotFoundError()
            if not _apply_finish(record, request.outcome):
                raise AppError(
                    ErrorCode.EXECUTION_CONFLICT,
                    "The reservation is already finished with a different outcome",
                    409,
                )
            return UsageRecordView(
                reservation_id=record.id,
                status=record.status,
                recorded=True,
            )


class BillingService:
    def __init__(self, factory: async_sessionmaker[AsyncSession], actor: Identity) -> None:
        self.factory = factory
        self.actor = actor

    async def _reject_overlap(self, db: AsyncSession, business_id: UUID) -> None:
        rows = await repository.active_subscriptions(db, business_id)
        for index, left in enumerate(rows):
            for right in rows[index + 1 :]:
                if overlaps(
                    left.period_start, left.period_end, right.period_start, right.period_end
                ):
                    raise VersionConflictError("The subscription period overlaps an active period")

    async def _offers(self, db: AsyncSession, now: datetime) -> list[SubscriptionOffer]:
        return [
            SubscriptionOffer(plan=r.plan, version=r.version)
            for r in await repository.catalog(db, now)
            if r.plan.effective_at <= now and r.plan.status == "ACTIVE"
        ]

    async def _overview(
        self, db: AsyncSession, business_id: UUID, now: datetime
    ) -> tuple[SubscriptionView | None, Plan | None, list[QuotaView], SubscriptionView | None]:
        await self._reject_overlap(db, business_id)
        rights = await repository.rights_subscription(db, business_id, now)
        row = await repository.current_subscription(db, business_id, now)
        if row is None:
            row = await repository.latest_subscription(db, business_id)
        view = subscription_view(row) if row is not None else None
        if view is not None and row is not None and row.period_end <= now:
            view = view.model_copy(update={"status": "EXPIRED"})
        plan: Plan | None = None
        views: list[QuotaView] = []
        if row is not None:
            plan = Plan.model_validate(
                (await repository.plan_revision(db, row.plan_id, row.plan_version)).snapshot
            )
        if rights is not None and plan is not None:
            views = await quota_views(db, business_id, rights, plan, now)
        scheduled = await repository.scheduled_subscription(db, business_id, now)
        return (
            view,
            plan,
            views,
            subscription_view(scheduled) if scheduled is not None else None,
        )

    async def quota(self) -> QuotaOverview:
        async with self.factory.begin() as db:
            business_id = await repository.require_business(db, self.actor)
            now = datetime.now(UTC)
            view, plan, views, scheduled = await self._overview(db, business_id, now)
            return QuotaOverview(
                subscription=view,
                plan=plan,
                quota=views,
                scheduled=scheduled,
                calculated_at=now,
            )

    async def calculated(self) -> CalculatedRequest:
        async with self.factory.begin() as db:
            business_id = await repository.require_business(db, self.actor)
            now = datetime.now(UTC)
            view, _plan, views, _scheduled = await self._overview(db, business_id, now)
            return CalculatedRequest(status="calculated", subscription=view, quota=views)

    async def check_limit(self, request: LimitCheckRequest) -> LimitDecision:
        async with self.factory.begin() as db:
            business_id = await repository.require_business(db, self.actor)
            now = datetime.now(UTC)
            offers = await self._offers(db, now)
            await self._reject_overlap(db, business_id)
            if request.quantity < 1:
                return LimitDecision(
                    decision="REJECTED", reason="INVALID_QUANTITY", quota=None, plans=offers
                )
            rights = await repository.rights_subscription(db, business_id, now, lock=True)
            if rights is None:
                return LimitDecision(
                    decision="REJECTED",
                    reason="NO_ACTIVE_SUBSCRIPTION",
                    quota=None,
                    plans=offers,
                )
            plan = Plan.model_validate(
                (await repository.plan_revision(db, rights.plan_id, rights.plan_version)).snapshot
            )
            entitlement = entitlement_for_metric(plan, request.metric_code)
            if entitlement is None or not entitlement.enabled:
                return LimitDecision(
                    decision="REJECTED",
                    reason="ENTITLEMENT_DISABLED",
                    quota=None,
                    plans=offers,
                )
            window = metering_window(entitlement, rights.period_start, rights.period_end, now)
            if window is None:
                return LimitDecision(
                    decision="REJECTED",
                    reason="UNSUPPORTED_RESET_POLICY",
                    quota=None,
                    plans=offers,
                )
            used = await repository.usage_total(db, business_id, request.metric_code, window[0])
            limit = int(entitlement.quota_limit) if entitlement.quota_limit else None
            quota = QuotaView(
                metric_code=request.metric_code,
                used=used,
                limit=limit,
                remaining=remaining(limit, used),
                window_start=window[0],
                window_end=window[1],
            )
            if limit is not None and used + request.quantity > limit:
                return LimitDecision(
                    decision="REJECTED",
                    reason="QUOTA_EXHAUSTED",
                    quota=quota,
                    plans=offers,
                )
            return LimitDecision(decision="ALLOWED", reason="", quota=quota, plans=offers)
