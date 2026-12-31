from datetime import datetime
from uuid import UUID

from oxii.core.errors import ForbiddenError
from oxii.modules.knowledge.archive import Revision, archive_revision, latest_active
from oxii.modules.workspace.operations import Command, Context, Data, WorkspaceInput


class ArchiveInput(WorkspaceInput):
    version_id: UUID


class Archive(ArchiveInput, Command):
    document_id: UUID

    async def apply(self, ctx: Context) -> Data:
        ctx.require("editor", "owner")
        target = await ctx.get("revision", self.version_id)
        if target["document_id"] != str(self.document_id):
            raise ForbiddenError()
        tenant = ctx.actor.tenant_id
        rows = await ctx.find("revision", document_id=str(self.document_id))
        history = tuple(
            Revision(
                tenant,
                self.document_id,
                UUID(row["version_id"]),
                row["version"],
                datetime.fromisoformat(row["archived_at"]) if row["archived_at"] else None,
            )
            for row in rows
        )
        updated = archive_revision(history, self.version_id, tenant, can_edit=True, now=ctx.now)
        active = latest_active(updated, tenant)
        if not target["archived_at"]:
            target["archived_at"] = ctx.now.isoformat()
            await ctx.put("revision", self.version_id, target)
            doc = await ctx.get("document", self.document_id)
            doc.update(version_id=str(active.version_id), version=active.version)
            await ctx.put("document", self.document_id, doc)
        return {
            "status": "archived",
            "active_version_id": str(active.version_id),
            "document_id": str(self.document_id),
            "version_id": str(self.version_id),
            "archived": True,
        }
