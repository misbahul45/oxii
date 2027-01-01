from datetime import datetime
from uuid import UUID

from pydantic import Field

from oxii.modules.copilot.attribution import Fact, attribute_answer
from oxii.modules.copilot.citations import Evidence, cite_return_policy
from oxii.modules.knowledge.publish import active_source
from oxii.modules.knowledge.search import EmbeddingProvider, rank_active_subject_candidates
from oxii.modules.workspace.operations import Command, Context, Data


def evidence(ctx: Context, row: Data) -> Evidence:
    return Evidence(
        ctx.actor.tenant_id,
        UUID(row["document_id"]),
        UUID(row["version_id"]),
        datetime.fromisoformat(row["published_at"]),
        bytes.fromhex(row["digest"]),
        row["content"],
        True,
        not row["archived_at"],
    )


async def retrieve(ctx: Context, subject: str) -> list[Evidence]:
    ctx.require("owner")
    documents = await ctx.find("document", subject=subject)
    return [evidence(ctx, await active_source(ctx, UUID(row["version_id"]))) for row in documents]


class Answer(Command):
    question: str = Field(min_length=3, max_length=1000)
    subject: str = Field(default="retur", min_length=1, max_length=150)

    async def validate_replay(self, ctx: Context, result: Data) -> None:
        current = await retrieve(ctx, self.subject.casefold())
        if [str(item.document_version_id) for item in current] != result["sources"]:
            raise ValueError("Sources changed, repeat the search with a new key")

    async def apply(self, ctx: Context, *, embedder: EmbeddingProvider | None = None) -> Data:
        return await self.answer_with_evidence(ctx, embedder=embedder)

    async def answer_with_evidence(
        self, ctx: Context, *, embedder: EmbeddingProvider | None
    ) -> Data:
        subject = self.subject.casefold()
        if subject not in self.question.casefold():
            raise ValueError("Question must identify the requested subject")
        if embedder is None:
            items = await retrieve(ctx, subject)
        else:
            ctx.require("owner")
            ranked = await rank_active_subject_candidates(
                ctx, subject, self.question, embedder=embedder
            )
            items = [evidence(ctx, await active_source(ctx, item.version_id)) for item in ranked]
        tenant = ctx.actor.tenant_id
        answer = attribute_answer(
            tenant,
            subject,
            (Fact(tenant, item.document_version_id, subject, item.content, True) for item in items),
        )
        citations = []
        for item in items:
            row = await active_source(ctx, item.document_version_id)
            verified = cite_return_policy(item, tenant_id=tenant, current=evidence(ctx, row))
            citations.append(
                {
                    "document_id": str(verified.document_id),
                    "version_id": str(verified.document_version_id),
                    "quote": verified.quote,
                }
            )
        return {
            "status": "answered",
            "answer": answer.value,
            "limit": answer.limit,
            "sources": [str(key) for key in answer.sources],
            "citations": citations,
        }
