from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.api.decisions_router import OperationDep, Response
from oxii.api.middleware import get_request_id
from oxii.core.dependencies import get_identity, get_session_factory
from oxii.core.security import Identity
from oxii.modules.growth.campaigns import ApproveCampaign, ApproveCampaignInput, DraftCampaign
from oxii.modules.growth.customers import (
    RegisterCustomer,
    UpdateCustomerContact,
    UpdateCustomerContactInput,
)
from oxii.modules.growth.inbox import LinkConversation
from oxii.modules.growth.market import CompareMarketObservations, RecordMarketObservation
from oxii.modules.growth.service import growth_data
from oxii.modules.growth.strategy import PlanStrategy, ReviewStrategyProgress
from oxii.modules.workspace.operations import open_context

router = APIRouter(
    tags=["growth"],
    responses={
        401: {"description": "Sign in with a live session"},
        403: {"description": "Workspace or object access denied"},
        409: {"description": "Stale evidence, invalid transition or idempotency conflict"},
    },
)


@router.post("/strategy/requests")
async def plan_strategy(body: PlanStrategy, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/strategy/reviews")
async def review_strategy(body: ReviewStrategyProgress, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/market-intelligence/requests")
async def record_market_observation(body: RecordMarketObservation, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/market/compare")
async def compare_market_observations(
    body: CompareMarketObservations, op: OperationDep
) -> Response:
    return await op.run(body)


@router.post("/marketing/requests")
async def draft_campaign(body: DraftCampaign, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/campaigns/{campaign_id}/approval")
async def approve_campaign(
    campaign_id: UUID, body: ApproveCampaignInput, op: OperationDep
) -> Response:
    return await op.run(
        ApproveCampaign.model_validate({**body.model_dump(), "campaign_id": campaign_id})
    )


@router.post("/inbox/requests")
async def link_conversation(body: LinkConversation, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/customers/requests")
async def register_customer(body: RegisterCustomer, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/customers/{customer_id}/contact")
async def update_customer_contact(
    customer_id: UUID, body: UpdateCustomerContactInput, op: OperationDep
) -> Response:
    return await op.run(
        UpdateCustomerContact.model_validate({**body.model_dump(), "customer_id": customer_id})
    )


@router.get("/growth")
async def get_growth(
    workspace_slug: str,
    request: Request,
    actor: Annotated[Identity, Depends(get_identity)],
    factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
) -> Response:
    async with factory.begin() as db:
        ctx = await open_context(db, actor, workspace_slug)
        data = await growth_data(ctx, workspace_slug)
    return Response(data=data, request_id=get_request_id(request.scope))
