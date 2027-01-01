from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from oxii.core.database import Base
from oxii.modules.accounts.models import utcnow


class AutomationPolicy(Base):
    __tablename__ = "automation_policies"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "policy_key",
            name="uq_automation_policies_tenant_policy_key",
        ),
        CheckConstraint("version >= 1", name="version_positive"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    policy_key: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default="spending_approval_limit",
        server_default=text("'spending_approval_limit'"),
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    active_version_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey(
            "policy_versions.id",
            name="fk_automation_policies_active_version_id_policy_versions",
            ondelete="SET NULL",
            use_alter=True,
        ),
        nullable=True,
    )
    version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default=text("1")
    )
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
        server_default=func.now(),
    )


class PolicyVersion(Base):
    __tablename__ = "policy_versions"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "policy_id",
            "revision_number",
            name="uq_policy_versions_tenant_policy_revision",
        ),
        CheckConstraint("revision_number >= 1", name="revision_number_positive"),
        CheckConstraint(
            "status IN ('draft', 'active', 'superseded', 'paused')",
            name="status_valid",
        ),
        CheckConstraint(
            "spending_limit_amount >= 0",
            name="spending_limit_non_negative",
        ),
        CheckConstraint("currency IN ('IDR', 'USD')", name="currency_valid"),
        CheckConstraint(
            "requires_approval_above >= 0",
            name="approval_threshold_non_negative",
        ),
        CheckConstraint(
            "requires_approval_above <= spending_limit_amount",
            name="approval_within_limit",
        ),
        CheckConstraint("max_actions_per_day >= 1", name="max_actions_positive"),
        Index(
            "uq_policy_versions_single_active",
            "tenant_id",
            "policy_id",
            unique=True,
            postgresql_where=text("status = 'active'"),
        ),
        Index(
            "ix_policy_versions_tenant_policy_created",
            "tenant_id",
            "policy_id",
            "created_at",
        ),
        Index("ix_policy_versions_tenant_correlation", "tenant_id", "correlation_id"),
        Index(
            "ix_policy_versions_tenant_activation_correlation",
            "tenant_id",
            "activation_correlation_id",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    policy_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("automation_policies.id", ondelete="CASCADE"), nullable=False
    )
    revision_number: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False)
    spending_limit_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    currency: Mapped[str] = mapped_column(
        String(8), nullable=False, default="IDR", server_default=text("'IDR'")
    )
    requires_approval_above: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    max_actions_per_day: Mapped[int] = mapped_column(
        Integer, nullable=False, default=20, server_default=text("20")
    )
    emergency_stop: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    event_name: Mapped[str] = mapped_column(String(96), nullable=False)
    correlation_id: Mapped[str] = mapped_column(String(128), nullable=False)
    activation_correlation_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    activated_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    activated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    superseded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
        server_default=func.now(),
    )


class PolicyIdempotencyRecord(Base):
    __tablename__ = "policy_idempotency_records"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("tenants.id", ondelete="CASCADE"), primary_key=True
    )
    operation: Mapped[str] = mapped_column(String(64), primary_key=True)
    idempotency_key: Mapped[str] = mapped_column(String(128), primary_key=True)
    request_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    response_status: Mapped[int] = mapped_column(Integer, nullable=False)
    response_body: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now()
    )
