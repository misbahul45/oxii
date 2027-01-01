from __future__ import annotations

from uuid import UUID

from oxii.core.errors import NotFoundError
from oxii.modules.import_sync.commands import _preview_payload
from oxii.modules.import_sync.domain import IMPORT_REQUEST_KIND, JOB_KIND
from oxii.modules.workspace.operations import Context, Data


async def list_imports(ctx: Context) -> list[Data]:
    jobs = await ctx.find(JOB_KIND)
    return sorted(jobs, key=lambda job: str(job.get("updated_at") or ""), reverse=True)


async def get_import(ctx: Context, import_id: UUID) -> Data:
    job = await ctx.lookup(JOB_KIND, import_id)
    if job is None:
        raise NotFoundError(message="Import not found")
    return await _preview_payload(ctx, job)


async def lookup_import_request(ctx: Context, request_id: str) -> Data:
    cleaned = request_id.strip()
    if not cleaned or len(cleaned) > 128:
        raise NotFoundError(message="Import request not found")
    rows = await ctx.find(IMPORT_REQUEST_KIND, request_id=cleaned)
    if not rows:
        raise NotFoundError(message="Import request not found")
    return rows[0]
