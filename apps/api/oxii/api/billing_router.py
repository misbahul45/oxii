from typing import Annotated

from fastapi import APIRouter, Depends, Header, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.api.middleware import get_request_id
from oxii.core.dependencies import get_identity, get_session_factory
from oxii.core.security import Identity
from oxii.modules.billing.schemas import (
    BillingResponse,
    CalculatedRequest,
    LimitCheckRequest,
    LimitDecision,
    QuotaOverview,
)
from oxii.modules.billing.service import BillingService

router = APIRouter(prefix="/billing", tags=["billing"])


def get_billing(
    response: Response,
    actor: Annotated[Identity, Depends(get_identity)],
    factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
) -> BillingService:
    response.headers["Cache-Control"] = "no-store"
    return BillingService(factory, actor)


Service = Annotated[BillingService, Depends(get_billing)]


@router.get("/quota")
async def billing_quota(request: Request, service: Service) -> BillingResponse[QuotaOverview]:
    return BillingResponse(data=await service.quota(), request_id=get_request_id(request.scope))


@router.post("/requests")
async def billing_request(
    request: Request,
    service: Service,
    key: Annotated[str | None, Header(alias="Idempotency-Key", pattern=r"^\S{1,200}$")] = None,
) -> BillingResponse[CalculatedRequest]:
    return BillingResponse(
        data=await service.calculated(), request_id=get_request_id(request.scope)
    )


@router.post("/limits")
async def billing_limits(
    request: Request,
    service: Service,
    body: LimitCheckRequest,
    key: Annotated[str, Header(alias="Idempotency-Key", pattern=r"^\S{1,200}$")],
) -> BillingResponse[LimitDecision]:
    return BillingResponse(
        data=await service.check_limit(body), request_id=get_request_id(request.scope)
    )
