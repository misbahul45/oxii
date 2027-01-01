from __future__ import annotations

import re
import uuid
from collections.abc import Callable, Coroutine
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from starlette.exceptions import HTTPException as StarletteHTTPException

from oxii.api.exception_handlers import (
    app_error_handler,
    http_exception_handler,
    unhandled_exception_handler,
    validation_error_handler,
)
from oxii.api.middleware import get_request_id
from oxii.core.dependencies import get_identity, get_session_factory
from oxii.core.errors import AppError
from oxii.core.security import Identity
from oxii.modules.automation_policy.domain import DEFAULT_POLICY_KEY
from oxii.modules.automation_policy.schemas import (
    ActivatePolicyRevisionRequest,
    AutomationPolicyOverviewResponse,
    CreatePolicyRequest,
    PolicyMutationResponse,
    PolicyRequestLookupResponse,
)
from oxii.modules.automation_policy.service import AutomationPolicyService

REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{8,128}$")


def _resolve_correlation_id(request: Request) -> str:
    incoming = request.headers.get("x-request-id", "").strip()
    if REQUEST_ID_PATTERN.match(incoming):
        return incoming
    return get_request_id(request.scope)


class NoStorePolicyRoute(APIRoute):
    def get_route_handler(self) -> Callable[[Request], Coroutine[Any, Any, Response]]:
        original_handler = super().get_route_handler()

        async def handler(request: Request) -> Response:
            request_id = _resolve_correlation_id(request)
            request.scope.setdefault("state", {})["request_id"] = request_id
            try:
                response = await original_handler(request)
            except AppError as exc:
                response = await app_error_handler(request, exc)
            except RequestValidationError as exc:
                response = await validation_error_handler(request, exc)
            except StarletteHTTPException as exc:
                response = await http_exception_handler(request, exc)
            except Exception as exc:
                response = await unhandled_exception_handler(request, exc)
            response.headers["Cache-Control"] = "no-store"
            response.headers["x-request-id"] = request_id
            return response

        return handler


automation_policy_router = APIRouter(tags=["automation-policy"], route_class=NoStorePolicyRoute)
automation_policies_router = APIRouter(tags=["automation-policy"], route_class=NoStorePolicyRoute)

SessionFactory = Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)]
CurrentIdentity = Annotated[Identity, Depends(get_identity)]
IdempotencyKey = Annotated[str, Header(alias="Idempotency-Key")]


def get_automation_policy_service(session_factory: SessionFactory) -> AutomationPolicyService:
    return AutomationPolicyService(session_factory=session_factory)


Service = Annotated[AutomationPolicyService, Depends(get_automation_policy_service)]


@automation_policy_router.get(
    "",
    response_model=AutomationPolicyOverviewResponse,
    summary="Get active automation policy and paginated revision history",
)
@automation_policy_router.get(
    "/",
    response_model=AutomationPolicyOverviewResponse,
    include_in_schema=False,
)
async def get_policy_overview(
    *,
    request: Request,
    identity: CurrentIdentity,
    service: Service,
    policy_key: str = Query(default=DEFAULT_POLICY_KEY, min_length=1, max_length=64),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> AutomationPolicyOverviewResponse:
    request_id = get_request_id(request.scope)
    data = await service.get_overview(
        identity=identity,
        policy_key=policy_key,
        limit=limit,
        offset=offset,
    )
    return AutomationPolicyOverviewResponse(data=data, request_id=request_id)


@automation_policy_router.post(
    "/requests",
    response_model=PolicyMutationResponse,
    summary="Create a spending approval limit policy revision",
    include_in_schema=False,
)
async def create_policy_request(
    *,
    request: Request,
    body: CreatePolicyRequest,
    identity: CurrentIdentity,
    service: Service,
    idempotency_key: IdempotencyKey,
) -> PolicyMutationResponse:
    request_id = get_request_id(request.scope)
    data = await service.create_policy_request(
        identity=identity,
        body=body,
        idempotency_key=idempotency_key,
        correlation_id=request_id,
    )
    return PolicyMutationResponse(data=data, request_id=request_id)


@automation_policy_router.get(
    "/requests/{request_id}",
    response_model=PolicyRequestLookupResponse,
    summary="Lookup policy mutation status by correlation request ID",
)
async def lookup_policy_request(
    *,
    request: Request,
    request_id: str,
    identity: CurrentIdentity,
    service: Service,
) -> PolicyRequestLookupResponse:
    correlation_id = get_request_id(request.scope)
    data = await service.lookup_request(identity=identity, request_id=request_id)
    return PolicyRequestLookupResponse(data=data, request_id=correlation_id)


@automation_policies_router.post(
    "/{policy_id}/activate",
    response_model=PolicyMutationResponse,
    summary="Activate an existing draft or paused automation policy revision",
    include_in_schema=False,
)
async def activate_policy_revision(
    *,
    request: Request,
    policy_id: uuid.UUID,
    body: ActivatePolicyRevisionRequest,
    identity: CurrentIdentity,
    service: Service,
    idempotency_key: IdempotencyKey,
) -> PolicyMutationResponse:
    request_id = get_request_id(request.scope)
    data = await service.activate_policy_revision(
        identity=identity,
        policy_id=policy_id,
        body=body,
        idempotency_key=idempotency_key,
        correlation_id=request_id,
    )
    return PolicyMutationResponse(data=data, request_id=request_id)
