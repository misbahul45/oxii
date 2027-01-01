from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.api.middleware import get_request_id
from oxii.core.config import Settings, get_settings
from oxii.core.dependencies import get_identity, get_session_factory
from oxii.core.security import Identity
from oxii.modules.billing.payments import (
    SIGNATURE_HEADER,
    PaymentService,
    apply_webhook,
)
from oxii.modules.billing.schemas import (
    BillingResponse,
    CheckoutRequest,
    CheckoutResult,
    InvoiceDetail,
    InvoiceList,
    PaymentList,
    WebhookResult,
)

router = APIRouter(prefix="/payments", tags=["payments"])


def get_payments(
    response: Response,
    actor: Annotated[Identity, Depends(get_identity)],
    factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> PaymentService:
    response.headers["Cache-Control"] = "no-store"
    return PaymentService(factory, actor, provider=settings.payments_provider)


Service = Annotated[PaymentService, Depends(get_payments)]


@router.post("/checkout")
async def checkout(
    request: Request,
    service: Service,
    body: CheckoutRequest,
    key: Annotated[str, Header(alias="Idempotency-Key", pattern=r"^\S{1,200}$")],
) -> BillingResponse[CheckoutResult]:
    request_id = get_request_id(request.scope)
    return BillingResponse(
        data=await service.checkout(body, key, request_id), request_id=request_id
    )


@router.get("/invoices")
async def list_invoices(request: Request, service: Service) -> BillingResponse[InvoiceList]:
    return BillingResponse(data=await service.invoices(), request_id=get_request_id(request.scope))


@router.get("/invoices/{invoice_id}")
async def invoice_detail(
    request: Request, service: Service, invoice_id: UUID
) -> BillingResponse[InvoiceDetail]:
    return BillingResponse(
        data=await service.invoice_detail(invoice_id), request_id=get_request_id(request.scope)
    )


@router.get("")
async def list_payments(request: Request, service: Service) -> BillingResponse[PaymentList]:
    return BillingResponse(data=await service.payments(), request_id=get_request_id(request.scope))


@router.post("/webhook")
async def payment_webhook(
    request: Request,
    factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> BillingResponse[WebhookResult]:
    raw_body = await request.body()
    result = await apply_webhook(
        factory,
        secret=settings.payments_webhook_secret_value,
        signature=request.headers.get(SIGNATURE_HEADER),
        raw_body=raw_body,
    )
    return BillingResponse(data=result, request_id=get_request_id(request.scope))
