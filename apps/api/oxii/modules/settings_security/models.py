from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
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

VALID_PURPOSE_SQL = (
    "purpose IN ("
    "'optional_analytics', "
    "'optional_product_telemetry', "
    "'optional_marketing_insights', "
    "'optional_ai_processing', "
    "'optional_ai_training'"
    ")"
)
VALID_DECISION_SQL = "decision IN ('granted', 'revoked')"
WITHDRAWN_CONSISTENCY_SQL = (
    "(decision = 'revoked' AND withdrawn_at IS NOT NULL) "
    "OR (decision = 'granted' AND withdrawn_at IS NULL)"
)


class ConsentState(Base):
    __tablename__ = "consent_states"
    __table_args__ = (
        CheckConstraint(VALID_PURPOSE_SQL, name="purpose_valid"),
        CheckConstraint(VALID_DECISION_SQL, name="decision_valid"),
        CheckConstraint("version >= 1", name="version_positive"),
        CheckConstraint(WITHDRAWN_CONSISTENCY_SQL, name="withdrawn_consistency"),
    )

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("tenants.id", ondelete="CASCADE"), primary_key=True
    )
    purpose: Mapped[str] = mapped_column(String(64), primary_key=True)
    policy_version: Mapped[str] = mapped_column(String(32), nullable=False)
    decision: Mapped[str] = mapped_column(String(16), nullable=False)
    version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default=text("1")
    )
    last_record_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    decided_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    decided_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now()
    )
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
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


class ConsentRecord(Base):
    __tablename__ = "consent_records"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "purpose",
            "version",
            name="uq_consent_records_tenant_purpose_version",
        ),
        CheckConstraint(VALID_PURPOSE_SQL, name="purpose_valid"),
        CheckConstraint(VALID_DECISION_SQL, name="decision_valid"),
        CheckConstraint("version >= 1", name="version_positive"),
        CheckConstraint(WITHDRAWN_CONSISTENCY_SQL, name="withdrawn_consistency"),
        Index(
            "ix_consent_records_tenant_user_purpose_decided",
            "tenant_id",
            "user_id",
            "purpose",
            "decided_at",
        ),
        Index("ix_consent_records_tenant_decided", "tenant_id", "decided_at"),
        Index("ix_consent_records_tenant_correlation", "tenant_id", "correlation_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    purpose: Mapped[str] = mapped_column(String(64), nullable=False)
    policy_version: Mapped[str] = mapped_column(String(32), nullable=False)
    decision: Mapped[str] = mapped_column(String(16), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    event_name: Mapped[str] = mapped_column(String(96), nullable=False)
    correlation_id: Mapped[str] = mapped_column(String(128), nullable=False)
    decided_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now()
    )
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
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


class ConsentIdempotencyRecord(Base):
    __tablename__ = "consent_idempotency_records"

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
