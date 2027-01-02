=from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query, Request

from oxii.api.support_router import (
    AdminIdentity,
    NoStoreRoute,
    SessionFactory,
    resolve_correlation_id,
)
from oxii.modules.administration.schemas import (
    AccessReviewData,
    AccountListData,
    AccountMutationBody,
    AccountMutationData,
    AdjustmentBody,
    AdjustmentData,
    AdjustmentListData,
    AdminActionListData,
    GrantListData,
    NewAccessRequestBody,
    NewAccessRequestData,
    ReviewAccessRequestBody,
    RevokeGrantBody,
    RevokeGrantData,
)
from oxii.modules.administration.service import AdministrationService
from oxii.modules.support.schemas import Envelope

router = APIRouter(tags=["administration"], route_class=NoStoreRoute)

IdempotencyKey = Annotated[str, Header(alias="Idempotency-Key")]


def get_administration_service(session_factory: SessionFactory) -> AdministrationService:
    return AdministrationService(session_factory=session_factory)


Service = Annotated[AdministrationService, Depends(get_administration_service)]


@router.post(
    "/admin/requests",
    response_model=Envelope[AccessReviewData],
    summary="Tinjau permintaan akses dukungan terbatas; audit memuat alasan dan masa berlaku",
)
async def review_access_request(
    *,
    request: Request,
    body: ReviewAccessRequestBody,
    idempotency_key: IdempotencyKey,
    identity: AdminIdentity,
    service: Service,
) -> Envelope[AccessReviewData]:
    request_id = resolve_correlation_id(request)
    data = await service.review_access_request(
        identity=identity,
        body=body,
        idempotency_key=idempotency_key,
        correlation_id=request_id,
    )
    return Envelope(data=data, request_id=request_id)


@router.post(
    "/admin/requests/new",
    response_model=Envelope[NewAccessRequestData],
    summary="Catat permintaan akses dukungan terbatas baru tanpa persetujuan pemilik",
)
async def create_access_request(
    *,
    request: Request,
    body: NewAccessRequestBody,
    idempotency_key: IdempotencyKey,
    identity: AdminIdentity,
    service: Service,
) -> Envelope[NewAccessRequestData]:
    request_id = resolve_correlation_id(request)
    data = await service.create_access_request(
        identity=identity,
        body=body,
        idempotency_key=idempotency_key,
        correlation_id=request_id,
    )
    return Envelope(data=data, request_id=request_id)


@router.get(
    "/admin/requests",
    response_model=Envelope[GrantListData],
    summary="Daftar permintaan akses dukungan terbatas",
)
async def list_access_requests(
    *,
    request: Request,
    identity: AdminIdentity,
    service: Service,
    status: Annotated[str | None, Query(max_length=16)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Envelope[GrantListData]:
    request_id = resolve_correlation_id(request)
    data = await service.list_access_requests(
        identity=identity, status=status, limit=limit, offset=offset
    )
    return Envelope(data=data, request_id=request_id)


@router.get(
    "/admin/support-grants",
    response_model=Envelope[GrantListData],
    summary="Daftar grant aktif milik ADMIN yang sedang berjalan",
)
async def list_active_support_grants(
    *,
    request: Request,
    identity: AdminIdentity,
    service: Service,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Envelope[GrantListData]:
    request_id = resolve_correlation_id(request)
    data = await service.list_active_grants(identity=identity, limit=limit, offset=offset)
    return Envelope(data=data, request_id=request_id)


@router.post(
    "/admin/support-grants/{grant_id}/revoke",
    response_model=Envelope[RevokeGrantData],
    summary="Cabut akses dukungan sementara; setiap penggunaan dapat diaudit",
)
async def revoke_support_grant(
    *,
    request: Request,
    grant_id: str,
    body: RevokeGrantBody,
    idempotency_key: IdempotencyKey,
    identity: AdminIdentity,
    service: Service,
) -> Envelope[RevokeGrantData]:
    request_id = resolve_correlation_id(request)
    data = await service.revoke_grant(
        identity=identity,
        grant_id=grant_id,
        body=body,
        idempotency_key=idempotency_key,
        correlation_id=request_id,
    )
    return Envelope(data=data, request_id=request_id)


@router.get(
    "/admin/accounts",
    response_model=Envelope[AccountListData],
    summary="Daftar akun platform tanpa isi bisnis",
)
async def list_accounts(
    *,
    request: Request,
    identity: AdminIdentity,
    service: Service,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Envelope[AccountListData]:
    request_id = resolve_correlation_id(request)
    data = await service.list_accounts(identity=identity, limit=limit, offset=offset)
    return Envelope(data=data, request_id=request_id)


@router.post(
    "/admin/accounts/{user_id}/suspend",
    response_model=Envelope[AccountMutationData],
    summary="Tangguhkan akun; sesi dicabut dan tercatat tanpa akses isi bisnis",
)
async def suspend_account(
    *,
    request: Request,
    user_id: str,
    body: AccountMutationBody,
    idempotency_key: IdempotencyKey,
    identity: AdminIdentity,
    service: Service,
) -> Envelope[AccountMutationData]:
    request_id = resolve_correlation_id(request)
    data = await service.suspend_account(
        identity=identity,
        user_id=user_id,
        body=body,
        idempotency_key=idempotency_key,
        correlation_id=request_id,
    )
    return Envelope(data=data, request_id=request_id)


@router.post(
    "/admin/accounts/{user_id}/restore",
    response_model=Envelope[AccountMutationData],
    summary="Pulihkan akun yang ditangguhkan; pemulihan tercatat",
)
async def restore_account(
    *,
    request: Request,
    user_id: str,
    body: AccountMutationBody,
    idempotency_key: IdempotencyKey,
    identity: AdminIdentity,
    service: Service,
) -> Envelope[AccountMutationData]:
    request_id = resolve_correlation_id(request)
    data = await service.restore_account(
        identity=identity,
        user_id=user_id,
        body=body,
        idempotency_key=idempotency_key,
        correlation_id=request_id,
    )
    return Envelope(data=data, request_id=request_id)


@router.get(
    "/admin/adjustments",
    response_model=Envelope[AdjustmentListData],
    summary="Daftar koreksi langganan yang tercatat",
)
async def list_adjustments(
    *,
    request: Request,
    identity: AdminIdentity,
    service: Service,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Envelope[AdjustmentListData]:
    request_id = resolve_correlation_id(request)
    data = await service.list_adjustments(identity=identity, limit=limit, offset=offset)
    return Envelope(data=data, request_id=request_id)


@router.post(
    "/admin/adjustments",
    response_model=Envelope[AdjustmentData],
    summary="Koreksi langganan; menyimpan alasan, nilai sebelum dan sesudah serta pelaku",
)
async def create_adjustment(
    *,
    request: Request,
    body: AdjustmentBody,
    idempotency_key: IdempotencyKey,
    identity: AdminIdentity,
    service: Service,
) -> Envelope[AdjustmentData]:
    request_id = resolve_correlation_id(request)
    data = await service.create_adjustment(
        identity=identity,
        body=body,
        idempotency_key=idempotency_key,
        correlation_id=request_id,
    )
    return Envelope(data=data, request_id=request_id)


@router.get(
    "/admin/actions",
    response_model=Envelope[AdminActionListData],
    summary="Jejak audit tindakan administratif",
)
async def list_admin_actions(
    *,
    request: Request,
    identity: AdminIdentity,
    service: Service,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Envelope[AdminActionListData]:
    request_id = resolve_correlation_id(request)
    data = await service.list_actions(identity=identity, limit=limit, offset=offset)
    return Envelope(data=data, request_id=request_id)
