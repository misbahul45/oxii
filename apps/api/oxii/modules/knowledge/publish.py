from datetime import datetime
from hashlib import sha256
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from pydantic import Field
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.security import Identity
from oxii.modules.knowledge.publication import Draft, Publication, publish
from oxii.modules.workspace.operations import Command, Context, Data, open_context

if TYPE_CHECKING:
    from oxii.modules.knowledge.search import EmbeddingProvider


def publication(ctx: Context, row: Data) -> Publication:
    draft = Draft(
        ctx.actor.tenant_id,
        UUID(row["document_id"]),
        UUID(row["version_id"]),
        row["version"],
        row["content"],
    )
    return Publication(
        draft, datetime.fromisoformat(row["published_at"]), bytes.fromhex(row["digest"])
    )


async def active_source(ctx: Context, version_id: UUID) -> Data:
    ctx.require("owner", "editor")
    row = await ctx.get("revision", version_id)
    doc = await ctx.get("document", UUID(row["document_id"]))
    if row["archived_at"] or doc["version_id"] != str(version_id):
        raise ValueError("Document version is no longer active")
    if sha256(row["content"].encode()).hexdigest() != row["digest"]:
        raise ValueError("Document integrity check failed")
    return row


async def read_source(db: AsyncSession, actor: Identity, slug: str, version_id: UUID) -> Data:
    return await active_source(await open_context(db, actor, slug), version_id)


class Publish(Command):
    document_id: UUID
    subject: str = Field(min_length=1, max_length=150)
    version: int = Field(ge=1)
    content: str = Field(min_length=1, max_length=16000)

    async def apply(self, ctx: Context) -> Data:
        ctx.require("editor", "owner")
        doc = await ctx.lookup("document", self.document_id)
        current = None
        if doc:
            if doc["subject"] != self.subject.casefold():
                raise ValueError("Document subject cannot change")
            current = publication(ctx, await ctx.get("revision", UUID(doc["latest_id"])))
        version_id = uuid4()
        draft = Draft(ctx.actor.tenant_id, self.document_id, version_id, self.version, self.content)
        result = publish(
            draft, tenant_id=ctx.actor.tenant_id, can_publish=True, current=current, now=ctx.now
        )
        header = {
            "subject": self.subject.casefold(),
            "document_id": str(self.document_id),
            "version_id": str(version_id),
            "version": self.version,
        }
        row = {
            **header,
            "published_at": ctx.now.isoformat(),
            "digest": result.content_digest.hex(),
            "content": self.content,
            "archived_at": None,
        }
        await ctx.put("revision", version_id, row)
        await ctx.put("document", self.document_id, {**header, "latest_id": str(version_id)})
        await active_source(ctx, version_id)
        return {**header, "status": "published"}

    async def apply_with_vectors(self, ctx: Context, *, embedder: "EmbeddingProvider") -> Data:
        from oxii.modules.knowledge.search import store_revision_vectors

        result = await self.apply(ctx)
        indexed = await store_revision_vectors(ctx, UUID(result["version_id"]), embedder=embedder)
        return {**result, "indexed_vectors": indexed}
