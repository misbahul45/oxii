from abc import ABC, abstractmethod
from dataclasses import dataclass, replace
from datetime import datetime
from hashlib import sha256
from typing import TYPE_CHECKING, Any, ClassVar, Protocol, runtime_checkable
from uuid import UUID, uuid5
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.config import get_settings
from oxii.core.errors import ForbiddenError, IdempotencyConflictError
from oxii.core.security import Identity
from oxii.modules.accounts.models import Tenant
from oxii.modules.audit.models import AuditLog
from oxii.modules.auth.idempotency import normalize_key
from oxii.modules.foundation.models import Product, ProductPrice
from oxii.modules.jobs.models import Job
from oxii.modules.jobs.repository import create_event
from oxii.modules.notice_delivery import deliver
from oxii.modules.workspace.models import WorkspaceRecord
from oxii.modules.workspace.repository import resolve_workspace
from oxii.modules.workspaces.business_repository import BusinessOwnershipRepository

if TYPE_CHECKING:
    from oxii.modules.knowledge.search import EmbeddingProvider

type Data = dict[str, Any]


@runtime_checkable
class VectorIndexedCommand(Protocol):
    async def apply_with_vectors(
        self, ctx: "Context", *, embedder: "EmbeddingProvider"
    ) -> "Data": ...


@dataclass(frozen=True, slots=True)
class Context:
    db: AsyncSession
    actor: Identity
    now: datetime

    def require(self, *roles: str) -> None:
        if self.actor.role not in roles:
            raise ForbiddenError()

    async def lookup(self, kind: str, key: UUID) -> Data | None:
        record: Data | None = await self.db.scalar(
            select(WorkspaceRecord.payload).where(
                WorkspaceRecord.tenant_id == self.actor.tenant_id,
                WorkspaceRecord.kind == kind,
                WorkspaceRecord.id == key,
            )
        )

        return record

    async def get(self, kind: str, key: UUID) -> Data:
        if kind in {"product", "product_price"}:
            product = await self.db.scalar(
                select(Product)
                .where(Product.tenant_id == self.actor.tenant_id, Product.id == key)
                .with_for_update()
            )
            if product is None:
                raise ForbiddenError()
            if kind == "product":
                return {"id": str(key), "sku": product.sku, "name": product.name}
            prices = await self.db.scalars(
                select(ProductPrice)
                .where(
                    ProductPrice.tenant_id == self.actor.tenant_id,
                    ProductPrice.product_id == key,
                    ProductPrice.effective_at <= self.now,
                )
                .order_by(ProductPrice.effective_at.desc())
            )
            history = prices.all()
            if not history:
                raise ValueError("No effective product price")
            return {
                "tenant_id": str(self.actor.tenant_id),
                "amount": int(history[0].amount),
                "version": len(history),
                "active": not await self.find("archived_product", product_id=str(key)),
            }
        record = await self.lookup(kind, key)
        if record is None:
            if kind in {"settings", "policy"} and key == self.actor.tenant_id:
                raise ValueError("Configure workspace settings and policy first")
            raise ForbiddenError()
        return record

    async def find(self, kind: str, **filters: str) -> list[Data]:
        statement = select(WorkspaceRecord.payload).where(
            WorkspaceRecord.tenant_id == self.actor.tenant_id,
            WorkspaceRecord.kind == kind,
            WorkspaceRecord.payload.contains(filters),
        )
        return list(await self.db.scalars(statement.order_by(WorkspaceRecord.id)))

    async def verify_price(self, key: UUID, amount: int, version: int) -> None:
        try:
            async with self.db.begin_nested():
                latest = await self.get("product_price", key)
        except DBAPIError as exc:
            if exc.connection_invalidated or getattr(exc.orig, "sqlstate", None) != "57014":
                raise
            raise TimeoutError("Price verification interrupted") from exc
        if not latest["active"] or latest["amount"] != amount or latest["version"] != version:
            raise ValueError("Price update conflict")

    async def put(self, kind: str, key: UUID, value: Data) -> None:
        if kind == "product_price":
            self.db.add(
                ProductPrice(
                    tenant_id=self.actor.tenant_id,
                    product_id=key,
                    effective_at=self.now,
                    amount=value["amount"],
                )
            )
            await self.db.flush()
            return
        if kind == "execution" and value["status"] in {"completed", "failed"}:
            existing = await self.lookup(kind, key)
            failed = value["status"] == "failed"
            event = "execution.completed.v1"
            if existing is None:
                self.db.add(
                    Job(
                        id=key,
                        tenant_id=self.actor.tenant_id,
                        user_id=self.actor.user_id,
                        task="Apply approved product price",
                        job_type="price_change",
                        status=value["status"],
                        attempt_count=1,
                        started_at=self.now,
                        completed_at=None if failed else self.now,
                        result=value["result"],
                    )
                )
                await self.db.flush()
            elif not failed:
                job = await self.db.scalar(
                    select(Job)
                    .where(
                        Job.tenant_id == self.actor.tenant_id,
                        Job.id == key,
                        Job.job_type == "price_change",
                    )
                    .with_for_update()
                )
                if job is None:
                    raise ValueError("Price job missing")
                job.status = "completed"
                job.attempt_count += 1
                job.completed_at = self.now
                event = "execution.verified.v1"
            await create_event(
                self.db,
                job_id=key,
                tenant_id=self.actor.tenant_id,
                event_type="execution.verification_failed.v1" if failed else event,
                payload={"action_id": value["action_id"], "version": value["proposal_version"]},
            )
        statement = insert(WorkspaceRecord).values(
            tenant_id=self.actor.tenant_id, kind=kind, id=key, payload=value
        )
        await self.db.execute(
            statement.on_conflict_do_update(
                index_elements=["tenant_id", "kind", "id"], set_={"payload": value}
            )
        )


class WorkspaceInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    workspace_slug: str = Field(min_length=1, max_length=100)


class Command(WorkspaceInput, ABC):
    def receipt_digest(self, actor: Identity) -> str:
        return sha256(self.model_dump_json().encode()).hexdigest()

    def response_data(self, ctx: Context, result: Data) -> Data:
        return result

    @abstractmethod
    async def apply(self, ctx: Context) -> Data: ...

    async def validate_replay(self, ctx: Context, result: Data) -> None:
        return None


async def verified_owner_context(ctx: Context) -> Context:
    ctx.require("owner", "USER")
    classification = await BusinessOwnershipRepository().classify_and_sync_ownership(
        ctx.db, user_id=ctx.actor.user_id, persist=False
    )
    ownership = classification.ownership
    if (
        classification.status != "verified"
        or ownership is None
        or ownership.ownership_status != "verified"
        or ownership.owner_user_id != ctx.actor.user_id
        or ownership.tenant_id != ctx.actor.tenant_id
    ):
        raise ForbiddenError()
    return replace(ctx, actor=replace(ctx.actor, role="owner"))


class BusinessCommand(Command):
    legacy_role: ClassVar[str]

    async def authorized_context(self, ctx: Context) -> Context:
        if ctx.actor.role == self.legacy_role:
            return ctx
        return await verified_owner_context(ctx)


class ConfigureWorkspace(Command):
    timezone: str = Field(min_length=1, max_length=100)

    async def apply(self, ctx: Context) -> Data:
        ctx.require("owner")
        try:
            ZoneInfo(self.timezone)
        except ZoneInfoNotFoundError as exc:
            raise ValueError("Unknown business timezone") from exc
        await ctx.put("settings", ctx.actor.tenant_id, {"timezone": self.timezone})
        return await ctx.get("settings", ctx.actor.tenant_id)


async def _session_context(db: AsyncSession, actor: Identity, slug: str) -> Context:
    await db.execute(select(func.set_config("app.tenant_id", str(actor.tenant_id), True)))
    await db.execute(select(Tenant.id).where(Tenant.id == actor.tenant_id).with_for_update())
    workspace = await resolve_workspace(db, actor, slug)
    if get_settings().is_production_like and workspace.membership_role != "USER":
        raise ForbiddenError()
    current = replace(actor, role=workspace.membership_role)
    now = (await db.execute(select(func.clock_timestamp()))).scalar_one()
    return Context(db, current, now)


async def open_context(db: AsyncSession, actor: Identity, slug: str) -> Context:
    ctx = await _session_context(db, actor, slug)
    return await verified_owner_context(ctx) if ctx.actor.role == "USER" else ctx


async def perform(
    db: AsyncSession,
    actor: Identity,
    command: Command,
    key: str,
    *,
    correlation_id: str | None = None,
    embedder: "EmbeddingProvider | None" = None,
) -> Data:
    receipt_id = uuid5(actor.user_id, normalize_key(key))
    operation = type(command).__name__
    digest = command.receipt_digest(actor)
    ctx = await _session_context(db, actor, command.workspace_slug)
    current = ctx.actor
    if isinstance(command, BusinessCommand):
        authorized = await command.authorized_context(ctx)
    elif current.role == "USER":
        authorized = await verified_owner_context(ctx)
    else:
        authorized = ctx
    receipt = await ctx.lookup("receipt", receipt_id)
    if receipt is not None:
        ctx.require(receipt["role"])
        if receipt["operation"] != operation or receipt["digest"] != digest:
            raise IdempotencyConflictError()
        result: Data = receipt["result"]
        await command.validate_replay(authorized, result)
        return command.response_data(authorized, result)
    if embedder is not None and isinstance(command, VectorIndexedCommand):
        result = await command.apply_with_vectors(authorized, embedder=embedder)
    else:
        result = await command.apply(authorized)
    await db.flush()
    if (await resolve_workspace(db, actor, command.workspace_slug)).membership_role != current.role:
        raise ForbiddenError()
    await deliver(authorized, operation, receipt_id)
    await ctx.put(
        "receipt",
        receipt_id,
        {"operation": operation, "digest": digest, "role": current.role, "result": result},
    )
    event = {
        "SelectSummaryPeriod": "command_center.visible.v1",
        "PlanStrategy": "strategy.planned.v1",
        "RecordMarketObservation": "market_intelligence.recorded.v1",
        "DraftCampaign": "marketing.draft.v1",
        "ConfirmOrder": "sales.confirmed.v1",
        "LinkConversation": "inbox.linked.v1",
        "RegisterCustomer": "customers.active.v1",
        "RegisterProduct": "catalog.active.v1",
        "ReserveStock": "inventory.reserved.v1",
        "CreatePurchaseOrder": "procurement.ordered.v1",
        "PostExpense": "finance.posted.v1",
        "ComputeMetric": "analytics.computed.v1",
        "FreezeBusinessSnapshot": "digital_twin.frozen.v1",
        "SimulatePriceChange": "sandbox.simulated.v1",
        "Evaluate": "outcome.evaluated.v1",
        "SaveSummaryPeriod": "command_center.period_selected.v1",
        "ReviewStrategyProgress": "strategy.progress_reviewed.v1",
        "CompareMarketObservations": "market.observations_compared.v1",
        "ApproveCampaign": "campaign.approved.v1",
        "CancelOrder": "sales.order_cancelled.v1",
        "UpdateCustomerContact": "customer.contact_updated.v1",
        "ArchiveProduct": "catalog.product_archived.v1",
        "ReleaseReservation": "inventory.reservation_released.v1",
        "RecordReceipt": "procurement.goods_partially_received.v1",
        "RecordIncome": "finance.income_recorded.v1",
        "ComparePeriods": "analytics.periods_compared.v1",
        "CompareSnapshots": "digital_twin.snapshots_compared.v1",
        "CompareScenarios": "sandbox.scenarios_compared.v1",
        "RecordOutcomeFeedback": "outcome.feedback_recorded.v1",
        "RecordPayment": "sales.payment_recorded.v1",
        "RecordReturn": "sales.return_refunded.v1",
        "FulfillOrder": "sales.order_fulfilled.v1",
        "TransferStock": "inventory.stock_transferred.v1",
        "ReconcileStock": "inventory.stock_reconciled.v1",
        "ConfirmDraft": "sales.confirmed.v1",
        "PreviewReceipt": "multimodal.previewed.v1",
        "CorrectReceipt": "multimodal.extraction_corrected.v1",
        "SetPolicy": "automation_policy.active.v1",
        "ActivatePolicy": "automation.policy_activated.v1",
        "RequestRevision": "approval.revision_requested.v1",
        "ReadNotice": "notifications.read.v1",
        "SetNoticePreferences": "notification.preferences_updated.v1",
    }.get(operation)
    if operation == "ApproveDecision":
        event = f"approval.{result['status']}.v1"
    db.add(
        AuditLog(
            tenant_id=current.tenant_id,
            user_id=current.user_id,
            action=operation,
            resource_type="workspace_operation",
            resource_id=str(receipt_id),
            details={
                "event": event,
                "version": result.get("proposal_version", result.get("version")),
                "correlation_id": correlation_id or str(receipt_id),
            }
            if event
            else None,
        )
    )
    await db.flush()
    return command.response_data(authorized, result)
