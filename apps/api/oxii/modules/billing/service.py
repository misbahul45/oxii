import hashlib
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.errors import AppError, ErrorCode, IdempotencyConflictError, VersionConflictError
from oxii.core.security import Identity
from oxii.modules.billing import repository
from oxii.modules.billing.models import PlanRecord
from oxii.modules.billing.schemas import (
    Plan,
    PlanCatalog,
    PlanChange,
    PlanEntry,
    PlanHistory,
    PlanRevision,
)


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
