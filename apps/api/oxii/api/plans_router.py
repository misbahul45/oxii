from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.api.middleware import get_request_id
from oxii.core.dependencies import get_identity, get_session_factory
from oxii.core.security import Identity
from oxii.modules.billing.schemas import (
    PlanCatalog,
    PlanChange,
    PlanHistory,
    PlanResponse,
    PlanRevision,
)
from oxii.modules.billing.service import PlanService

router = APIRouter(prefix="/plans", tags=["plans"])


def get_plans(
    response: Response,
    actor: Annotated[Identity, Depends(get_identity)],
    factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
) -> PlanService:
    response.headers["Cache-Control"] = "no-store"
    return PlanService(factory, actor)


Service = Annotated[PlanService, Depends(get_plans)]


@router.get("")
async def list_plans(request: Request, service: Service) -> PlanResponse[PlanCatalog]:
    return PlanResponse(data=await service.catalog(), request_id=get_request_id(request.scope))


@router.get("/{plan_id}/versions")
async def plan_versions(
    request: Request,
    service: Service,
    plan_id: UUID,
    before_version: Annotated[int | None, Query(ge=1, le=2147483647)] = None,
) -> PlanResponse[PlanHistory]:
    return PlanResponse(
        data=await service.history(plan_id, before_version),
        request_id=get_request_id(request.scope),
    )


@router.post("")
async def change_plan(
    request: Request,
    service: Service,
    change: PlanChange,
    key: Annotated[str, Header(alias="Idempotency-Key", pattern=r"^\S{1,200}$")],
) -> PlanResponse[PlanRevision]:
    request_id = get_request_id(request.scope)
    return PlanResponse(data=await service.submit(change, key, request_id), request_id=request_id)
