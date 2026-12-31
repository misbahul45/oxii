from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Literal, Protocol
from uuid import UUID

from oxii.infrastructure.llm.base import ReasoningOutput
from oxii.modules.orchestration.context import AgentExecutionContext, ContextErrorCode


@dataclass(frozen=True, slots=True)
class UsageOperation:
    business_id: UUID
    account_id: UUID
    operation_id: str
    correlation_id: str
    metric_code: Literal["AI_REQUEST"] = "AI_REQUEST"
    quantity: int = 1


@dataclass(frozen=True, slots=True)
class Reservation:
    operation: UsageOperation
    reservation_id: UUID
    status: Literal["RESERVED", "DUPLICATE", "REJECTED"]


class UsageProvider(Protocol):
    async def reserve(self, operation: UsageOperation) -> Reservation: ...

    async def finish(
        self, reservation: Reservation, outcome: Literal["COMMITTED", "FAILED"]
    ) -> bool: ...


class UsageDenied(Exception):
    pass


async def metered_call(
    usage: UsageProvider | None,
    context: AgentExecutionContext,
    iteration: int,
    invoke: Callable[[], Awaitable[ReasoningOutput]],
) -> ReasoningOutput:
    if usage is None:
        raise UsageDenied("USAGE_UNAVAILABLE")
    operation = UsageOperation(
        context.business_id,
        context.authenticated_user_id,
        f"job:{context.job_id}:ai.run:{iteration}",
        context.correlation_id,
    )
    try:
        reservation = await usage.reserve(operation)
    except Exception as exc:
        raise UsageDenied("USAGE_UNAVAILABLE") from exc
    if not isinstance(reservation, Reservation) or reservation.operation != operation:
        raise UsageDenied("USAGE_MISMATCH")
    if reservation.status != "RESERVED" or not reservation.reservation_id:
        raise UsageDenied(
            "USAGE_DUPLICATE" if reservation.status == "DUPLICATE" else "USAGE_REJECTED"
        )
    succeeded = False
    try:
        result = await invoke()
        succeeded = True
        return result
    finally:
        try:
            recorded = await usage.finish(reservation, "COMMITTED" if succeeded else "FAILED")
        except Exception as exc:
            raise UsageDenied("USAGE_RECONCILIATION_REQUIRED") from exc
        if recorded is not True:
            raise UsageDenied("USAGE_RECONCILIATION_REQUIRED")


def can_retry_job(code: str) -> bool:
    return (
        code != "BUSINESS_CONTEXT_DENIED"
        and not code.startswith("USAGE_")
        and code not in set(ContextErrorCode)
    )
