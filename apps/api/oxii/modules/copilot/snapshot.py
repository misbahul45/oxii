import re
from datetime import date, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select

from oxii.modules.analytics.metrics import read_revenue
from oxii.modules.copilot.answer import Answer
from oxii.modules.foundation.models import Product, ProductPrice
from oxii.modules.knowledge.search import EmbeddingProvider
from oxii.modules.workspace.models import WorkspaceRecord
from oxii.modules.workspace.operations import Context, Data


def resolve_followup(question: str, previous: Data) -> str:
    revenue = any(
        e["kind"] == "tool.completed" and "revenue" in e["payload"]
        for e in previous.get("events", [])
    )
    if revenue and re.fullmatch(
        r"(?:(?:kalau|bagaimana|dibandingkan|dengan|bandingkan)\s+)"
        r"*(?:kemarin|hari ini|(?:bulan|minggu) (?:ini|lalu))[?.!]*",
        question,
        re.I,
    ):
        return "Omzet " + question
    return question


def period(text: str, today: date) -> tuple[date, date]:
    if "kemarin" in text:
        yesterday = today - timedelta(days=1)
        return yesterday, yesterday
    if "bulan lalu" in text:
        last = today.replace(day=1) - timedelta(days=1)
        return last.replace(day=1), last
    if "bulan ini" in text:
        return today.replace(day=1), today
    monday = today - timedelta(days=today.weekday())
    if "minggu lalu" in text:
        return monday - timedelta(days=7), monday - timedelta(days=1)
    if "minggu ini" in text:
        return monday, today
    return today, today


async def business_snapshot(
    ctx: Context,
    question: str,
    previous: str = "",
    *,
    embedder: EmbeddingProvider | None = None,
) -> Data:
    ctx.require("owner")
    text = question.casefold()
    snapshot: Data = {"sources": [], "captured_at": ctx.now.isoformat(), "subject": ""}
    if re.search(r"\b(omzet|pendapatan|penjualan|pemasukan)\b", text):
        settings = await ctx.lookup("settings", ctx.actor.tenant_id)
        if not settings:
            return snapshot
        zone = settings["timezone"]
        today = ctx.now.astimezone(ZoneInfo(zone)).date()
        totals = await read_revenue(ctx, zone)
        start, end = period(text, today)
        amounts = [v for d, v in totals.items() if start <= d <= end]
        snapshot.update(
            revenue=sum(amounts),
            day=start.isoformat() if start == end else f"{start} hingga {end}",
            timezone=zone,
            currency="IDR",
            has_fulfilled_orders=bool(amounts),
            basis="Total kuantitas dikali harga satuan pada pesanan yang telah dipenuhi.",
        )
        return snapshot
    subject_column = WorkspaceRecord.payload["subject"].astext
    subjects = await ctx.db.scalars(
        select(subject_column)
        .where(
            WorkspaceRecord.tenant_id == ctx.actor.tenant_id,
            WorkspaceRecord.kind == "document",
            subject_column.is_not(None),
        )
        .distinct()
    )
    matches = [
        name
        for name in subjects
        if name and re.search(r"(?<![\w-])" + re.escape(name) + r"(?![\w-])", text)
    ]
    subject = max(matches, key=len, default="")
    if (
        not subject
        and previous
        and re.search(r"\b(itu|tadi|tersebut|caranya|lanjut|jelaskan lagi)\b", text)
    ):
        subject = previous
    if subject:
        try:
            result = await Answer(
                workspace_slug="internal", subject=subject, question=f"Informasi {subject}"
            ).apply(ctx, embedder=embedder)
        except ValueError:
            return snapshot
        snapshot.update(
            subject=subject, sources=result["citations"][:5], answer=result["answer"][:4000]
        )
    return snapshot


async def catalog_snapshot(ctx: Context) -> Data:
    ctx.require("owner")
    products = await ctx.db.scalars(
        select(Product)
        .where(
            Product.tenant_id == ctx.actor.tenant_id,
            select(ProductPrice.id)
            .where(
                ProductPrice.tenant_id == ctx.actor.tenant_id,
                ProductPrice.product_id == Product.id,
                ProductPrice.effective_at <= ctx.now,
            )
            .exists(),
        )
        .order_by(Product.sku)
        .limit(11)
    )
    prices = []
    rows = products.all()
    for product in rows[:10]:
        price = await ctx.get("product_price", product.id)
        if price["active"]:
            prices.append(
                {
                    "sku": product.sku,
                    "name": product.name,
                    "amount": price["amount"],
                    "version": price["version"],
                }
            )
    return {
        "prices": prices,
        "currency": "IDR",
        "truncated": len(rows) > 10,
        "priced_at": ctx.now.isoformat(),
    }
