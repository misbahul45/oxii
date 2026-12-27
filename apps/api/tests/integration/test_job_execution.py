from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest
from langgraph.checkpoint.memory import InMemorySaver
from sqlalchemy.ext.asyncio import async_sessionmaker

from oxii.core.config import get_settings
from oxii.core.database import create_engine
from oxii.core.errors import AppError, JobNotFoundError
from oxii.core.security import Identity
from oxii.infrastructure.llm.mock import MockReasoningProvider
from oxii.infrastructure.redis.service import RedisKeys, RedisService
from oxii.modules.accounts.models import Tenant, User
from oxii.modules.jobs.service import JobService
from oxii.modules.jobs.types import JobStatus


class RecordingDispatcher:
    name = "recording"

    def __init__(self) -> None:
        self.deliveries: list[tuple[str, str]] = []

    async def publish(self, *, job_id: str, dispatch_id: str) -> None:
        self.deliveries.append((job_id, dispatch_id))


class MemoryCheckpointer:
    @asynccontextmanager
    async def session(self) -> AsyncIterator[InMemorySaver]:
        yield InMemorySaver()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_job_submission_execution_and_tenant_isolation() -> None:
    settings = get_settings()
    engine = create_engine(settings)
    async with engine.connect() as connection:
        transaction = await connection.begin()
        factory = async_sessionmaker(bind=connection, expire_on_commit=False)
        async with factory() as session, session.begin():
            tenant = Tenant(name="Test tenant", slug=f"test-{uuid4()}")
            session.add(tenant)
            await session.flush()
            user = User(tenant_id=tenant.id, email=f"{uuid4()}@example.test", password_hash="test")
            session.add(user)
            await session.flush()
            identity = Identity(
                user_id=user.id, tenant_id=tenant.id, email=user.email, role="member"
            )

        redis = AsyncMock(spec=RedisService)
        redis.keys = RedisKeys("test")
        redis.increment.return_value = 1
        redis.acquire_lock.return_value = True
        dispatcher = RecordingDispatcher()
        service = JobService(
            settings=settings,
            session_factory=factory,
            redis=redis,
            dispatcher=dispatcher,
            provider=MockReasoningProvider(),
            checkpointer_factory=MemoryCheckpointer(),
        )
        submission = await service.submit_job(
            identity=identity, task="Analyze sales", idempotency_key="test-key"
        )
        duplicate = await service.submit_job(
            identity=identity, task="Analyze sales", idempotency_key="test-key"
        )
        assert duplicate.job_id == submission.job_id
        assert len(dispatcher.deliveries) == 1
        other_member = Identity(
            user_id=uuid4(),
            tenant_id=identity.tenant_id,
            email="member@example.test",
            role="member",
        )
        with pytest.raises(AppError) as conflict:
            await service.submit_job(
                identity=other_member, task="Analyze sales", idempotency_key="test-key"
            )
        assert conflict.value.status_code == 409
        outcome = await service.execute_delivery(
            submission.job_id, UUID(dispatcher.deliveries[0][1])
        )
        assert outcome.status is JobStatus.COMPLETED
        detail = await service.get_job_detail(identity=identity, job_id=submission.job_id)
        assert detail.result is not None
        other = Identity(
            user_id=uuid4(), tenant_id=uuid4(), email="other@example.test", role="member"
        )
        with pytest.raises(JobNotFoundError):
            await service.get_job_detail(identity=other, job_id=submission.job_id)
        await transaction.rollback()
    await engine.dispose()
