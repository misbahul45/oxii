from base64 import b64encode
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Form, Request, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.api.decisions_router import OperationDep, Response
from oxii.api.middleware import get_request_id
from oxii.core.dependencies import get_identity, get_session_factory
from oxii.core.errors import PayloadTooLargeError
from oxii.core.security import Identity
from oxii.modules.multimodal.receipts import (
    MAX_BYTES,
    CorrectionInput,
    CorrectReceipt,
    PreviewReceipt,
)
from oxii.modules.workspace.operations import open_context, verified_owner_context

router = APIRouter(tags=["multimodal"])


@router.post("/multimodal/requests")
async def preview_receipt(
    file: UploadFile,
    workspace_slug: Annotated[str, Form(min_length=1, max_length=100)],
    op: OperationDep,
) -> Response:
    raw = await file.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise PayloadTooLargeError()
    return await op.run(
        PreviewReceipt(
            workspace_slug=workspace_slug,
            image=b64encode(raw).decode(),
            mime=file.content_type or "",
        )
    )


@router.post("/documents/{document_id}/corrections")
async def correct_receipt(document_id: UUID, body: CorrectionInput, op: OperationDep) -> Response:
    return await op.run(CorrectReceipt(document_id=document_id, **body.model_dump()))


@router.get("/multimodal")
async def recent_receipts(
    workspace_slug: str,
    request: Request,
    actor: Annotated[Identity, Depends(get_identity)],
    factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
) -> Response:
    async with factory.begin() as db:
        ctx = await verified_owner_context(await open_context(db, actor, workspace_slug))
        rows = await ctx.find("receipt_preview")
        rows.sort(key=lambda row: row["created_at"], reverse=True)
        return Response(data={"receipts": rows}, request_id=get_request_id(request.scope))
