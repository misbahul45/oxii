from typing import TYPE_CHECKING, Literal
from uuid import UUID

if TYPE_CHECKING:
    from oxii.modules.workspace.operations import Context, Data

Category = Literal["actions", "knowledge", "signals"]
EVENTS: dict[str, tuple[Category, str]] = {
    "Propose": ("actions", "Usulan perubahan harga dibuat"),
    "Approve": ("actions", "Usulan harga disetujui"),
    "ApproveDecision": ("actions", "Keputusan usulan harga tercatat"),
    "RequestRevision": ("actions", "Revisi usulan diminta"),
    "Cancel": ("actions", "Usulan harga dibatalkan"),
    "Execute": ("actions", "Hasil eksekusi tersedia"),
    "Retry": ("actions", "Verifikasi harga selesai"),
    "Publish": ("knowledge", "Pengetahuan baru diterbitkan"),
    "Archive": ("knowledge", "Dokumen diarsipkan"),
    "Acknowledge": ("signals", "Sinyal usaha ditinjau"),
}


async def preferences(ctx: "Context") -> "Data":
    return await ctx.lookup("notice_preferences", ctx.actor.user_id) or {
        "version": 0,
        "categories": ["actions", "knowledge", "signals"],
    }


async def deliver(ctx: "Context", operation: str, key: UUID) -> None:
    if operation not in EVENTS or ctx.actor.role != "owner":
        return
    category, title = EVENTS[operation]
    if category not in (await preferences(ctx))["categories"]:
        return
    await ctx.put(
        "notification",
        key,
        {
            "id": str(key),
            "owner_id": str(ctx.actor.user_id),
            "version": 1,
            "title": title,
            "category": category,
            "status": "unread",
            "created_at": ctx.now.isoformat(),
        },
    )
