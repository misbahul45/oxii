from uuid import uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.core.errors import ForbiddenError
from oxii.modules.knowledge.publish import Publish
from oxii.modules.notifications import ReadNotice, SetNoticePreferences, inbox
from oxii.modules.workspace.operations import open_context
from tests.integration.workspace_case import shop_factory as shop_factory


@pytest.mark.integration
async def test_notification_delivery_and_read_once(shop_factory) -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop = shop_factory(db)
            actor = await shop.provision_user()
            ctx = await open_context(db, actor, shop.tenant.slug)
            assert (await inbox(ctx))["unread"] == 0
            fields = dict(subject="retur", document_id=uuid4(), version=1, content="Nota asli")
            publish_key = str(uuid4())
            for _ in range(2):
                await shop.run("USER", Publish, key=publish_key, **fields)
            data = await inbox(ctx)
            assert data["unread"] == len(data["items"]) == 1
            notice = data["items"][0]
            assert notice["category"] == "knowledge"
            key = str(uuid4())
            for _ in range(2):
                result = await shop.run(
                    "USER", ReadNotice, key=key, notice_id=notice["id"], version=1
                )
                assert result["status"] == "read"
            assert (await inbox(ctx))["unread"] == 0
            assert len(await ctx.find("notification_event", event="notifications.read.v1")) == 1
            with pytest.raises(ValueError):
                await shop.run("USER", ReadNotice, notice_id=notice["id"], version=1)
            foreign = uuid4()
            await ctx.put("notification", foreign, {**notice, "owner_id": str(uuid4())})
            with pytest.raises(ForbiddenError):
                await shop.run("USER", ReadNotice, notice_id=foreign, version=1)
            assert len((await inbox(ctx))["items"]) == 1
            await shop.run("USER", SetNoticePreferences, categories=["actions"], version=0)
            with pytest.raises(ValueError):
                await shop.run("USER", SetNoticePreferences, categories=[], version=0)
            await shop.run(
                "USER", Publish, **{**fields, "document_id": uuid4(), "subject": "kirim"}
            )
            fresh = await inbox(ctx)
            assert fresh["categories"] == ["actions"]
            assert fresh["unread"] == 0
            assert len(fresh["items"]) == 1
            with pytest.raises(ForbiddenError):
                await shop.run(
                    "USER", SetNoticePreferences, workspace_slug="foreign", categories=[], version=1
                )
    finally:
        await engine.dispose()


@pytest.mark.parametrize(
    "extra",
    [
        {"categories": ["other"]},
        {"categories": ["actions", "actions"]},
        {"categories": [], "channel": "sms"},
    ],
)
def test_reject_invalid_notice_settings(extra) -> None:
    with pytest.raises(ValidationError):
        SetNoticePreferences.model_validate({"workspace_slug": "shop", "version": 0, **extra})
