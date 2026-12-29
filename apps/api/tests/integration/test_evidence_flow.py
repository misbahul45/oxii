from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.core.errors import ForbiddenError
from oxii.modules.copilot.answer import Answer
from oxii.modules.copilot.returns import AskReturns
from oxii.modules.knowledge.publish import Publish
from oxii.modules.knowledge.withdraw import Archive
from tests.integration.workspace_case import shop_factory as shop_factory

pytestmark = pytest.mark.integration


async def test_evidence_is_reread_on_each_answer_and_replay(shop_factory) -> None:
    engine = create_engine(get_settings())
    try:
        async with AsyncSession(engine) as db:
            shop, other = shop_factory(db), shop_factory(db)
            doc = uuid4()
            ask = {"question": "Apa kebijakan retur?"}
            with pytest.raises(ValueError):
                await shop.run("owner", AskReturns, **ask)
            publish = {"document_id": doc, "subject": "retur", "version": 1}
            first = await shop.run("editor", Publish, content="Bukti pembelian", **publish)
            await other.run("editor", Publish, content="Rahasia", **publish)
            key = str(uuid4())
            answer = await shop.run("owner", AskReturns, key=key, **ask)
            assert answer["answer"] == "Bukti pembelian"
            assert answer == await shop.run("owner", AskReturns, key=key, **ask)
            with pytest.raises(ForbiddenError):
                await shop.run("member", AskReturns, **ask)
            archive = {"document_id": doc, "version_id": first["version_id"]}
            with pytest.raises(ValueError):
                await shop.run("editor", Archive, **archive)
            with pytest.raises(ForbiddenError):
                await other.run("editor", Archive, **archive)
            publish["version"] = 2
            second = await shop.run("editor", Publish, content="Nomor pesanan", **publish)
            await shop.run("editor", Archive, **archive)
            with pytest.raises(ValueError):
                await shop.run("owner", AskReturns, key=key, **ask)
            result = await shop.run("owner", Answer, subject="retur", **ask)
            assert result["sources"] == [second["version_id"]]
            assert result["answer"] == "Nomor pesanan"
            assert result["limit"] == "supplied_sources_only"
            await shop.run(
                "editor",
                Publish,
                document_id=uuid4(),
                subject="retur",
                version=1,
                content="Syarat berbeda",
            )
            for cls in (AskReturns, Answer):
                with pytest.raises(ValueError):
                    await shop.run("owner", cls, **ask)
    finally:
        await engine.dispose()
