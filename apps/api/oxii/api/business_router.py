from __future__ import annotations

import re
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.api.middleware import get_request_id
from oxii.core.config import get_settings
from oxii.core.dependencies import get_identity, get_session_factory
from oxii.core.security import Identity
from oxii.modules.workspaces.business_schemas import (
    BusinessProfileResponse,
    BusinessProfileUpdateRequest,
    BusinessProvisionRequest,
    BusinessProvisionResponse,
    IsolationAuditRequest,
    IsolationStatusResponse,
)
from oxii.modules.workspaces.business_service import BusinessService

REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{8,128}$")

business_router = APIRouter(tags=["business"])

SessionFactory = Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)]
CurrentIdentity = Annotated[Identity, Depends(get_identity)]
IdempotencyKey = Annotated[str, Header(alias="Idempotency-Key")]


def _correlation_id(request: Request) -> str:
    incoming = request.headers.get("x-request-id", "").strip()
    if REQUEST_ID_PATTERN.match(incoming):
        return incoming
    return get_request_id(request.scope)


def get_business_service(session_factory: SessionFactory) -> BusinessService:
    return BusinessService(settings=get_settings(), session_factory=session_factory)


Service = Annotated[BusinessService, Depends(get_business_service)]


def _no_store(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"


@business_router.get(
    "/business",
    response_model=BusinessProfileResponse,
    summary="Resolve the authenticated user's single verified business",
)
async def get_business(
    *,
    request: Request,
    response: Response,
    identity: CurrentIdentity,
    service: Service,
) -> BusinessProfileResponse:
    _no_store(response)
    data = await service.get_business(identity=identity)
    return BusinessProfileResponse(data=data, request_id=_correlation_id(request))


@business_router.post(
    "/business",
    response_model=BusinessProvisionResponse,
    summary="Provision or resolve the authenticated user's single business",
)
async def provision_business(
    *,
    request: Request,
    response: Response,
    body: BusinessProvisionRequest,
    idempotency_key: IdempotencyKey,
    identity: CurrentIdentity,
    service: Service,
) -> BusinessProvisionResponse:
    _no_store(response)
    correlation_id = _correlation_id(request)
    data = await service.provision_or_resolve_business(
        identity=identity,
        body=body,
        idempotency_key=idempotency_key,
        correlation_id=correlation_id,
    )
    return BusinessProvisionResponse(data=data, request_id=correlation_id)


@business_router.get(
    "/profile",
    response_model=BusinessProfileResponse,
    summary="Get the authenticated user's business profile",
)
async def get_profile(
    *,
    request: Request,
    response: Response,
    identity: CurrentIdentity,
    service: Service,
) -> BusinessProfileResponse:
    _no_store(response)
    data = await service.get_business(identity=identity)
    return BusinessProfileResponse(data=data, request_id=_correlation_id(request))


@business_router.post(
    "/profile",
    response_model=BusinessProfileResponse,
    summary="Update and confirm the authenticated user's business profile",
)
async def save_profile(
    *,
    request: Request,
    response: Response,
    body: BusinessProfileUpdateRequest,
    idempotency_key: IdempotencyKey,
    identity: CurrentIdentity,
    service: Service,
) -> BusinessProfileResponse:
    _no_store(response)
    correlation_id = _correlation_id(request)
    data = await service.save_profile(
        identity=identity,
        body=body,
        idempotency_key=idempotency_key,
        correlation_id=correlation_id,
    )
    return BusinessProfileResponse(data=data, request_id=correlation_id)


@business_router.get(
    "/isolation",
    response_model=IsolationStatusResponse,
    summary="Get ownership isolation and quarantine status for the authenticated account",
)
async def get_isolation(
    *,
    request: Request,
    response: Response,
    identity: CurrentIdentity,
    service: Service,
) -> IsolationStatusResponse:
    _no_store(response)
    data = await service.get_isolation_status(identity=identity)
    return IsolationStatusResponse(data=data, request_id=_correlation_id(request))


@business_router.post(
    "/isolation",
    response_model=IsolationStatusResponse,
    summary="Run ownership classification and quarantine audit without deleting data",
)
async def run_isolation(
    *,
    request: Request,
    response: Response,
    body: IsolationAuditRequest,
    idempotency_key: IdempotencyKey,
    identity: CurrentIdentity,
    service: Service,
) -> IsolationStatusResponse:
    _no_store(response)
    correlation_id = _correlation_id(request)
    data = await service.run_isolation_audit(
        identity=identity,
        body=body,
        idempotency_key=idempotency_key,
        correlation_id=correlation_id,
    )
    return IsolationStatusResponse(data=data, request_id=correlation_id)
