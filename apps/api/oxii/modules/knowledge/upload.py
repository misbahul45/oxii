from uuid import UUID

from pydantic import Field

from oxii.modules.knowledge.ingest import MAX_INGEST_BYTES, DocumentChunk
from oxii.modules.knowledge.publish import Publish
from oxii.modules.workspace.operations import Context, Data


class UploadPublish(Publish):
    content: str = Field(min_length=1, max_length=MAX_INGEST_BYTES)
    source_name: str = Field(min_length=1, max_length=255)
    source_mime: str = Field(min_length=1, max_length=100)
    declared_mime: str | None = Field(default=None, max_length=100)
    source_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    chunks: tuple[DocumentChunk, ...] = Field(min_length=1)

    async def apply(self, ctx: Context) -> Data:
        result = await super().apply(ctx)
        version_id = UUID(result["version_id"])
        source = await ctx.get("revision", version_id)
        await ctx.put(
            "revision",
            version_id,
            {
                **source,
                "source_name": self.source_name,
                "source_mime": self.source_mime,
                "declared_mime": self.declared_mime,
                "source_digest": self.source_digest,
                "chunk_count": len(self.chunks),
            },
        )
        for chunk in self.chunks:
            await ctx.put(
                "knowledge_chunk",
                UUID(hex=chunk.chunk_id[:32]),
                {
                    "chunk_id": chunk.chunk_id,
                    "index": chunk.index,
                    "document_id": str(self.document_id),
                    "version_id": str(version_id),
                    "heading_path": list(chunk.heading_path),
                    "section": chunk.section,
                    "page": chunk.page,
                    "text": chunk.text,
                    "digest": chunk.digest,
                },
            )
        return {**result, "chunk_count": len(self.chunks), "source_digest": self.source_digest}
