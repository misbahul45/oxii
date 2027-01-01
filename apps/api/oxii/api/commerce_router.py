from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.api.decisions_router import OperationDep, Response
from oxii.api.middleware import get_request_id
from oxii.core.dependencies import get_identity, get_session_factory
from oxii.core.security import Identity
from oxii.modules.commerce.catalog import ArchiveProduct, ArchiveProductInput, RegisterProduct
from oxii.modules.commerce.inventory import (
    ReconcileStock,
    ReleaseReservation,
    ReleaseReservationInput,
    ReserveStock,
    TransferStock,
)
from oxii.modules.commerce.procurement import (
    CreatePurchaseOrder,
    RecordReceipt,
    RecordReceiptInput,
)
from oxii.modules.commerce.sales import (
    CancelOrder,
    CancelOrderInput,
    ConfirmOrder,
    FulfillOrder,
    FulfillOrderInput,
    RecordPayment,
    RecordPaymentInput,
    RecordReturn,
    RecordReturnInput,
)
from oxii.modules.commerce.setup import SetupCommerce
from oxii.modules.commerce.snapshot import commerce_snapshot

router = APIRouter(
    tags=["commerce"],
    responses={
        401: {"description": "Sign in with a live session"},
        403: {"description": "Workspace or object access denied"},
        409: {"description": "Stale evidence, invalid transition or idempotency conflict"},
    },
)


@router.get("/commerce")
async def get_commerce(
    workspace_slug: str,
    request: Request,
    actor: Annotated[Identity, Depends(get_identity)],
    factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
) -> Response:
    async with factory.begin() as db:
        data = await commerce_snapshot(db, actor, workspace_slug)
    return Response(data=data, request_id=get_request_id(request.scope))


@router.post("/commerce/setup")
async def setup_commerce(body: SetupCommerce, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/sales/requests")
async def confirm_order(body: ConfirmOrder, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/orders/{order_id}/cancel")
async def cancel_order(order_id: UUID, body: CancelOrderInput, op: OperationDep) -> Response:
    return await op.run(CancelOrder.model_validate({**body.model_dump(), "order_id": order_id}))


@router.post("/orders/{order_id}/payments")
async def record_payment(order_id: UUID, body: RecordPaymentInput, op: OperationDep) -> Response:
    return await op.run(RecordPayment.model_validate({**body.model_dump(), "order_id": order_id}))


@router.post("/orders/{order_id}/returns")
async def record_return(order_id: UUID, body: RecordReturnInput, op: OperationDep) -> Response:
    return await op.run(RecordReturn.model_validate({**body.model_dump(), "order_id": order_id}))


@router.post("/orders/{order_id}/fulfillment")
async def fulfill_order(order_id: UUID, body: FulfillOrderInput, op: OperationDep) -> Response:
    return await op.run(FulfillOrder.model_validate({**body.model_dump(), "order_id": order_id}))


@router.post("/catalog/requests")
async def register_product(body: RegisterProduct, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/products/{product_id}/archive")
async def archive_product(
    product_id: UUID, body: ArchiveProductInput, op: OperationDep
) -> Response:
    return await op.run(
        ArchiveProduct.model_validate({**body.model_dump(), "product_id": product_id})
    )


@router.post("/inventory/requests")
async def reserve_stock(body: ReserveStock, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/stock-reservations/{reservation_id}/release")
async def release_reservation(
    reservation_id: UUID, body: ReleaseReservationInput, op: OperationDep
) -> Response:
    return await op.run(
        ReleaseReservation.model_validate({**body.model_dump(), "reservation_id": reservation_id})
    )


@router.post("/stock-transfers")
async def transfer_stock(body: TransferStock, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/stock-reconciliations")
async def reconcile_stock(body: ReconcileStock, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/procurement/requests")
async def create_purchase_order(body: CreatePurchaseOrder, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/purchase-orders/{order_id}/receipts")
async def record_receipt(order_id: UUID, body: RecordReceiptInput, op: OperationDep) -> Response:
    return await op.run(
        RecordReceipt.model_validate({**body.model_dump(), "purchase_order_id": order_id})
    )
