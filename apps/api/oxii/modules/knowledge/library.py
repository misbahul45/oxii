from hashlib import sha256
from uuid import UUID

from sqlalchemy import Integer, String, and_, cast, func, literal_column, or_, select
from sqlalchemy.orm import aliased
from sqlalchemy.sql import ColumnElement

from oxii.modules.workspace.models import WorkspaceRecord
from oxii.modules.workspace.operations import Context, Data


async def list_active_documents(
    ctx: Context, *, query: str = "", limit: int = 50, offset: int = 0
) -> Data:
    ctx.require("owner", "editor")
    document = aliased(WorkspaceRecord)
    revision = aliased(WorkspaceRecord)
    statement = (
        select(revision.payload)
        .join(
            document,
            and_(
                document.tenant_id == revision.tenant_id,
                document.kind == "document",
                document.payload["version_id"].astext == cast(revision.id, String),
                document.id.cast(String) == revision.payload["document_id"].astext,
            ),
        )
        .where(
            revision.tenant_id == ctx.actor.tenant_id,
            revision.kind == "revision",
            revision.payload["archived_at"].astext.is_(None),
        )
        .order_by(document.payload["subject"].astext, revision.id)
        .limit(limit)
        .offset(offset)
    )
    needle = query.strip().lower()
    if needle:
        language: ColumnElement[str] = literal_column("'simple'::regconfig", type_=String())
        statement = statement.where(
            or_(
                func.lower(document.payload["subject"].astext).contains(needle, autoescape=True),
                func.to_tsvector(language, revision.payload["content"].astext).op("@@")(
                    func.plainto_tsquery(language, needle)
                ),
            )
        )
    rows = (await ctx.db.scalars(statement)).all()
    items = []
    for row in rows:
        if sha256(row["content"].encode()).hexdigest() != row["digest"]:
            raise ValueError("Document integrity check failed")
        items.append(
            {
                "document_id": row["document_id"],
                "version_id": row["version_id"],
                "subject": row["subject"],
                "version": row["version"],
                "published_at": row["published_at"],
                "digest": row["digest"],
                "excerpt": row["content"][:240],
            }
        )
    return {"items": items, "limit": limit, "offset": offset}


async def list_document_versions(
    ctx: Context, document_id: UUID, *, limit: int = 50, offset: int = 0
) -> Data:
    ctx.require("owner", "editor")
    document = await ctx.get("document", document_id)
    revisions = (
        await ctx.db.scalars(
            select(WorkspaceRecord.payload)
            .where(
                WorkspaceRecord.tenant_id == ctx.actor.tenant_id,
                WorkspaceRecord.kind == "revision",
                WorkspaceRecord.payload["document_id"].astext == str(document_id),
            )
            .order_by(cast(WorkspaceRecord.payload["version"].astext, Integer).desc())
            .limit(limit)
            .offset(offset)
        )
    ).all()
    items = [
        {
            "version_id": row["version_id"],
            "version": row["version"],
            "published_at": row["published_at"],
            "archived_at": row["archived_at"],
            "digest": row["digest"],
            "source_name": row.get("source_name"),
            "source_mime": row.get("source_mime"),
            "active": row["version_id"] == document["version_id"] and not row["archived_at"],
        }
        for row in revisions
    ]
    return {"document_id": str(document_id), "items": items, "limit": limit, "offset": offset}
