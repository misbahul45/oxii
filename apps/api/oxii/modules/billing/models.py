from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from oxii.core.database import Base


class PlanRecord(Base):
    __tablename__ = "billing_plan_revisions"
    __table_args__ = (
        UniqueConstraint("actor_account_id", "key_hash", name="uq_plan_actor_key"),
        CheckConstraint("version >= 1", name="positive_version"),
        CheckConstraint("effective_at >= recorded_at", name="valid_activation"),
    )

    plan_id: Mapped[UUID] = mapped_column(primary_key=True)
    version: Mapped[int] = mapped_column(primary_key=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    effective_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    actor_account_id: Mapped[UUID | None]
    reason: Mapped[str] = mapped_column(String(180))
    request_id: Mapped[str] = mapped_column(String(128))
    key_hash: Mapped[str | None] = mapped_column(String(64))
    request_hash: Mapped[str | None] = mapped_column(String(64))
    snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB)
