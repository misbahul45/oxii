from uuid import UUID

from fastapi import APIRouter

from oxii.api.decisions_router import OperationDep, Response
from oxii.modules.commerce.drafts import ConfirmDraft, SaveDraft
from oxii.modules.workspace.operations import WorkspaceInput

router = APIRouter(tags=["commerce"])


@router.post("/sales/drafts")
async def save_draft(body: SaveDraft, op: OperationDep) -> Response:
    return await op.run(body)


@router.post("/orders/{order_id}/confirm")
async def confirm_draft(order_id: UUID, body: WorkspaceInput, op: OperationDep) -> Response:
    return await op.run(ConfirmDraft(workspace_slug=body.workspace_slug, order_id=order_id))
