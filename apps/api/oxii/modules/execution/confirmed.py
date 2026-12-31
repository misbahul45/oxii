from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select

from oxii.core.errors import ForbiddenError
from oxii.modules.actions.propose import price_payload_digest
from oxii.modules.execution.approval_gate import Proposal
from oxii.modules.execution.execute import Execute
from oxii.modules.orchestration.context import (
    APPROVAL_TTL,
    VALID_SUBSCRIPTION_STATUSES,
    AgentExecutionContext,
    JobIdentity,
)
from oxii.modules.workspace.models import WorkspaceRecord
from oxii.modules.workspace.operations import Context, Data


@dataclass(frozen=True, slots=True)
class Decision:
    approval_id: UUID
    proposal_id: UUID
    business_id: UUID
    version: int
    payload_sha256: str
    decision: str
    decided_by_account_id: UUID
    decided_at: datetime
    expires_at: datetime
    policy_version: str
    reauthenticated: bool


def authorize_price(
    context: AgentExecutionContext,
    action: UUID,
    record: Data,
    decision: Decision,
    policy: Data,
    now: datetime,
) -> UUID:
    if (
        context.account_status != "ACTIVE"
        or context.subscription_status not in VALID_SUBSCRIPTION_STATUSES
        or "ai.run" not in context.entitlements
        or (context.quota_remaining is not None and context.quota_remaining <= 0)
        or not context.policy.allows("execution.execute")
        or record.get("tenant_id") != str(context.tenant_id)
        or record.get("kind") != "price_change"
        or record.get("status") not in {"proposed", "approved"}
        or decision.decision != "APPROVED"
        or decision.proposal_id != action
        or decision.business_id != context.business_id
        or decision.decided_by_account_id != context.authenticated_user_id
        or decision.version < 1
        or decision.version != record.get("version")
        or decision.payload_sha256 != record.get("payload_sha256")
        or decision.payload_sha256 != price_payload_digest(record)
        or decision.policy_version != record.get("policy_version")
        or decision.policy_version != str(policy.get("version"))
        or policy.get("status") != "active"
        or decision.reauthenticated is not True
        or type(policy.get("threshold")) is not int
        or policy["threshold"] < 0
        or any(t.utcoffset() is None for t in (now, decision.decided_at, decision.expires_at))
        or not decision.decided_at <= now < decision.expires_at
        or decision.expires_at > decision.decided_at + APPROVAL_TTL
    ):
        raise ForbiddenError("A valid USER confirmation is required")
    return decision.approval_id


async def dispatch_price(
    ctx: Context,
    job: JobIdentity,
    action: UUID,
    resolve: Callable[[JobIdentity], Awaitable[AgentExecutionContext]],
    confirmation: Callable[[UUID, UUID], Awaitable[Decision]],
) -> Data:
    if job.user_id != ctx.actor.user_id or job.tenant_id != ctx.actor.tenant_id:
        raise ForbiddenError("Invalid execution owner")
    async with ctx.db.begin_nested():
        record = await ctx.db.scalar(
            select(WorkspaceRecord.payload)
            .where(
                WorkspaceRecord.tenant_id == job.tenant_id,
                WorkspaceRecord.kind == "action_proposal",
                WorkspaceRecord.id == action,
            )
            .with_for_update()
        )
        if record is None:
            raise ForbiddenError("Unknown proposal")
        access = await resolve(job)
        if (
            access.authenticated_user_id != job.user_id
            or access.job_id != job.job_id
            or access.tenant_id != job.tenant_id
            or not access.policy.allows("execution.execute")
        ):
            raise ForbiddenError("Invalid job context")
        if record["status"] == "executed":
            prior = await ctx.get("execution", UUID(record["execution_id"]))
            if prior.get("actor_id") != str(job.user_id) or prior["action_id"] != str(action):
                raise ForbiddenError("Invalid execution owner")
            return prior
        policy = await ctx.db.scalar(
            select(WorkspaceRecord.payload)
            .where(
                WorkspaceRecord.tenant_id == job.tenant_id,
                WorkspaceRecord.kind == "policy",
                WorkspaceRecord.id == job.tenant_id,
            )
            .with_for_update()
        )
        if policy is None:
            raise ForbiddenError("No active policy")
        await ctx.get("product_price", UUID(record["product_id"]))
        decision = await confirmation(access.business_id, action)
        now = datetime.now(UTC)
        bound = authorize_price(access, action, record, decision, policy, now)
        proposal = Proposal(
            job.tenant_id,
            action,
            decision.version,
            decision.policy_version,
            UUID(record["proposer_id"]),
        )
        command = Execute(workspace_slug=access.business_slug, action_id=action)
        return await command._apply_price(Context(ctx.db, ctx.actor, now), record, proposal, bound)
