from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from oxii.core.database import Base
from oxii.modules.accounts.models import utcnow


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


class SubscriptionRecord(Base):
    __tablename__ = "billing_subscriptions"
    __table_args__ = (
        UniqueConstraint("actor_account_id", "key_hash", name="uq_subscription_actor_key"),
        ForeignKeyConstraint(
            ["plan_id", "plan_version"],
            ["billing_plan_revisions.plan_id", "billing_plan_revisions.version"],
        ),
        CheckConstraint("version >= 1", name="subscription_version_positive"),
        CheckConstraint("plan_version >= 1", name="subscription_plan_version_positive"),
        CheckConstraint("period_end > period_start", name="subscription_period_ordered"),
        CheckConstraint(
            "status IN ('TRIALING','PENDING_PAYMENT','ACTIVE','PAST_DUE','CANCELED','EXPIRED')",
            name="subscription_status_valid",
        ),
        Index("ix_billing_subscriptions_business_period", "business_id", "period_start"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    business_id: Mapped[UUID] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"))
    plan_id: Mapped[UUID]
    plan_version: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(32))
    version: Mapped[int] = mapped_column(Integer, default=1, server_default=text("1"))
    period_start: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    cancel_at_period_end: Mapped[bool] = mapped_column(server_default=text("false"))
    actor_account_id: Mapped[UUID | None]
    reason: Mapped[str] = mapped_column(String(180))
    request_id: Mapped[str] = mapped_column(String(128))
    key_hash: Mapped[str | None] = mapped_column(String(64))
    request_hash: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, server_default=func.now()
    )


class SubscriptionCommandRecord(Base):
    __tablename__ = "billing_subscription_commands"
    __table_args__ = (Index("ix_billing_commands_recent", "business_id", "recorded_at"),)

    business_id: Mapped[UUID] = mapped_column(ForeignKey("tenants.id"), primary_key=True)
    actor_account_id: Mapped[UUID] = mapped_column(primary_key=True)
    key_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    request_hash: Mapped[str] = mapped_column(String(64))
    request_id: Mapped[str] = mapped_column(String(128))
    action: Mapped[str] = mapped_column(String(32))
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    response: Mapped[dict[str, Any]] = mapped_column(JSONB)


class UsageRecord(Base):
    __tablename__ = "billing_usage_records"
    __table_args__ = (
        UniqueConstraint("business_id", "operation_id", name="uq_usage_business_operation"),
        CheckConstraint("quantity >= 1", name="usage_quantity_positive"),
        CheckConstraint("status IN ('RESERVED','COMMITTED','FAILED')", name="usage_status_valid"),
        Index(
            "ix_billing_usage_business_metric_window",
            "business_id",
            "metric_code",
            "period_start",
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    business_id: Mapped[UUID] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"))
    account_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    metric_code: Mapped[str] = mapped_column(String(80))
    operation_id: Mapped[str] = mapped_column(String(200))
    quantity: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(32))
    period_start: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    request_hash: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, server_default=func.now()
    )
