from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Request

from oxii.api import administration_router as admin
from oxii.api import payments_router, support_router
from oxii.api.support_router import AdminIdentity, IdempotencyKey, NoStoreRoute
from oxii.modules.administration.schemas import AccountMutationBody, AccountMutationData
from oxii.modules.support.schemas import Envelope, TicketReplyBody, TicketReplyData

router = APIRouter(tags=["platform commands"], route_class=NoStoreRoute)
router.post("/payments")(payments_router.checkout)
router.post("/administration/requests")(admin.review_access_request)
router.post("/adjustments")(admin.create_adjustment)


@router.post("/accounts")
async def change_account(
    request: Request,
    user_id: UUID,
    action: Literal["suspend", "restore"],
    body: AccountMutationBody,
    idempotency_key: IdempotencyKey,
    identity: AdminIdentity,
    service: admin.Service,
) -> Envelope[AccountMutationData]:
    operation = admin.suspend_account if action == "suspend" else admin.restore_account
    return await operation(
        request=request,
        user_id=str(user_id),
        body=body,
        idempotency_key=idempotency_key,
        identity=identity,
        service=service,
    )


@router.post("/tickets")
async def reply_to_ticket(
    request: Request,
    ticket_id: UUID,
    body: TicketReplyBody,
    idempotency_key: IdempotencyKey,
    identity: AdminIdentity,
    service: support_router.Service,
) -> Envelope[TicketReplyData]:
    return await support_router.admin_reply_ticket(
        request=request,
        ticket_id=str(ticket_id),
        body=body,
        idempotency_key=idempotency_key,
        identity=identity,
        service=service,
    )
