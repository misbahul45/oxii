from uuid import UUID, uuid4

from pydantic import Field

from oxii.modules.workspace.operations import Command, Context, Data


class LinkConversation(Command):
    channel: str = Field(min_length=1, max_length=50)
    counterparty_number: str = Field(min_length=1, max_length=64)
    customer_id: UUID | None = None
    summary: str | None = Field(default=None, max_length=2000)

    async def apply(self, ctx: Context) -> Data:
        ctx.require("owner", "USER")
        number = self.counterparty_number.strip()
        if self.customer_id is not None:
            profile = await ctx.get("customer", self.customer_id)
            resolved = self.customer_id
        else:
            contacts = await ctx.find("customer_contact", phone=number)
            matches = {str(row["customer_id"]) for row in contacts if row.get("customer_id")}
            if len(matches) > 1:
                raise ValueError("Number matches multiple customers; choose a customer explicitly")
            if not matches:
                raise ValueError("No customer matches this number")
            resolved = UUID(matches.pop())
            profile = await ctx.get("customer", resolved)
        conversation_id = uuid4()
        channel = self.channel.strip()
        await ctx.put(
            "conversation",
            conversation_id,
            {
                "conversation_id": str(conversation_id),
                "channel": channel,
                "counterparty_number": number,
                "customer_id": str(resolved),
                "customer_code": profile.get("code"),
                "status": "linked",
                "owner_id": str(ctx.actor.user_id),
                "summary": (self.summary or "").strip() or None,
                "created_at": ctx.now.isoformat(),
            },
        )
        return {
            "conversation_id": str(conversation_id),
            "status": "linked",
            "customer_id": str(resolved),
            "customer_code": profile.get("code"),
            "channel": channel,
            "counterparty_number": number,
        }
