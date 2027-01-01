from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.api.middleware import get_request_id
from oxii.core.dependencies import get_identity, get_session_factory
from oxii.core.security import Identity
from oxii.modules.billing.schemas import (
    BillingResponse,
    FinishUsageRequest,
    ReservationView,
    UsageRecordView,
    UsageRequest,
)
from oxii.modules.billing.service import UsageService

router = APIRouter(prefix="/usage", tags=["usage"])


def get_usage(
    response: Response,
    actor: Annotated[Identity, Depends(get_identity)],
    factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
) -> UsageService:
    response.headers["Cache-Control"] = "no-store"
    return UsageService(factory, actor)


Service = Annotated[UsageService, Depends(get_usage)]


@router.post("")
async def reserve_usage(
    request: Request,
    service: Service,
    body: UsageRequest,
    key: Annotated[str, Header(alias="Idempotency-Key", pattern=r"^\S{1,200}$")],
) -> BillingResponse[ReservationView]:
    request_id = get_request_id(request.scope)
    return BillingResponse(data=await service.submit(body, key, request_id), request_id=request_id)


@router.post("/{reservation_id}/finish")
async def finish_usage(
    request: Request,
    service: Service,
    body: FinishUsageRequest,
    reservation_id: UUID,
) -> BillingResponse[UsageRecordView]:
    return BillingResponse(
        data=await service.finish(reservation_id, body),
        request_id=get_request_id(request.scope),
    )
