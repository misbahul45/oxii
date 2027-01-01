from typing import Annotated

from fastapi import APIRouter, Depends, Header, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.api.middleware import get_request_id
from oxii.core.dependencies import get_identity, get_session_factory
from oxii.core.security import Identity
from oxii.modules.billing.schemas import (
    BillingResponse,
    CurrentSubscription,
    SubscriptionInput,
    SubscriptionOverview,
    SubscriptionResult,
)
from oxii.modules.billing.service import SubscriptionService

router = APIRouter(prefix="/subscriptions", tags=["subscriptions"])


def get_subscriptions(
    response: Response,
    actor: Annotated[Identity, Depends(get_identity)],
    factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
) -> SubscriptionService:
    response.headers["Cache-Control"] = "no-store"
    return SubscriptionService(factory, actor)


Service = Annotated[SubscriptionService, Depends(get_subscriptions)]


@router.get("")
async def subscription_overview(
    request: Request, service: Service
) -> BillingResponse[SubscriptionOverview]:
    return BillingResponse(data=await service.overview(), request_id=get_request_id(request.scope))


@router.get("/current")
async def current_subscription(
    request: Request, service: Service
) -> BillingResponse[CurrentSubscription]:
    return BillingResponse(data=await service.current(), request_id=get_request_id(request.scope))


@router.post("")
async def submit_subscription(
    request: Request,
    service: Service,
    body: SubscriptionInput,
    key: Annotated[str, Header(alias="Idempotency-Key", pattern=r"^\S{1,200}$")],
) -> BillingResponse[SubscriptionResult]:
    request_id = get_request_id(request.scope)
    return BillingResponse(data=await service.submit(body, key, request_id), request_id=request_id)
