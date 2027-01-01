from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.api.decisions_router import OperationDep, Response
from oxii.api.middleware import get_request_id
from oxii.core.dependencies import get_identity, get_session_factory
from oxii.core.security import Identity
from oxii.modules.analytics.metrics import ComputeMetric
from oxii.modules.insights.analytics import ComparePeriods
from oxii.modules.insights.command_center import SaveSummaryPeriod, SelectSummaryPeriod
from oxii.modules.insights.digital_twin import CompareSnapshots, FreezeBusinessSnapshot
from oxii.modules.insights.finance import PostExpense, RecordIncome
from oxii.modules.insights.outcome import RecordOutcomeFeedback
from oxii.modules.insights.overview import read_insights
from oxii.modules.insights.sandbox import CompareScenarios, SimulatePriceChange
from oxii.modules.learning.evaluate import Evaluate
from oxii.modules.workspace.operations import open_context

router = APIRouter(
    tags=["insights"],
    responses={
        401: {"description": "Sign in with a live session"},
        403: {"description": "Workspace or object access denied"},
        409: {"description": "Stale evidence, invalid transition or idempotency conflict"},
    },
)


@router.get("/insights")
async def get_insights(
    workspace_slug: str,
    request: Request,
    actor: Annotated[Identity, Depends(get_identity)],
    factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
) -> Response:
    async with factory.begin() as db:
        ctx = await open_context(db, actor, workspace_slug)
        data = await read_insights(ctx, workspace_slug)
    return Response(data=data, request_id=get_request_id(request.scope))


@router.post("/command-center/requests")
async def select_summary_period(body: SelectSummaryPeriod, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/command-center/period")
async def save_summary_period(body: SaveSummaryPeriod, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/finance/requests")
async def post_expense(body: PostExpense, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/finance/income")
async def record_income(body: RecordIncome, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/analytics/requests")
async def compute_metric(body: ComputeMetric, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/analytics/period-comparison")
async def compare_periods(body: ComparePeriods, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/digital-twin/requests")
async def freeze_business_snapshot(body: FreezeBusinessSnapshot, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/digital-twin/snapshots/compare")
async def compare_snapshots(body: CompareSnapshots, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/sandbox/requests")
async def simulate_price_change(body: SimulatePriceChange, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/sandbox/scenarios/compare")
async def compare_scenarios(body: CompareScenarios, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/outcome/requests", operation_id="evaluate_api_v1_outcome_requests_post")
async def evaluate_outcome(body: Evaluate, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/outcomes/feedback")
async def record_outcome_feedback(body: RecordOutcomeFeedback, op: OperationDep) -> Response:
    return await op.run(body)
