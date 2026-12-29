import asyncio
import json
import os
from datetime import UTC, datetime
from uuid import uuid4, uuid5

from sqlalchemy.engine import make_url

from oxii.core.config import AppEnv, get_settings
from oxii.core.database import create_engine, create_session_factory
from oxii.core.security import Identity, hash_password
from oxii.modules.workspace.operations import Context
from oxii.scripts.seed_workspace import seed_workspace


async def main() -> None:
    settings = get_settings()
    url = make_url(settings.database_url)
    if settings.app_env != AppEnv.DEVELOPMENT or url.host != "postgres" or url.database != "oxii":
        raise RuntimeError("Local Docker database required")
    engine = create_engine(settings)
    slug = f"lab-{uuid4().hex[:12]}"
    try:
        async with create_session_factory(engine).begin() as db:
            key = await seed_workspace(db, slug, hash_password(os.environ["LAB_PASSWORD"]))
            actor = Identity(uuid5(key, "operator"), key, f"operator@{slug}.local", "operator")
            ctx = Context(db, actor, datetime.now(UTC))
            product = uuid5(key, "COF-01")
            previous, retry = uuid4(), uuid4()
            for execution in (previous, retry):
                record = {
                    "action_id": str(uuid4()),
                    "status": "completed",
                    "proposal_version": 1,
                    "completed_at": "2025-12-01T00:00:00+00:00",
                    "result": {
                        "kind": "price_change",
                        "product_id": str(product),
                        "to_amount": 18000,
                    },
                }
                await ctx.put("execution", execution, record)
            step = {
                "step_id": str(uuid4()),
                "name": "verify_price",
                "status": "failed",
                "attempts": 1,
                "max_attempts": 3,
                "lease_until": None,
            }
            await ctx.put("execution", retry, {**record, "status": "failed", "steps": [step]})
        print(json.dumps([slug, product, uuid5(key, "COF-02"), previous, retry], default=str))
    finally:
        await engine.dispose()


asyncio.run(main())
