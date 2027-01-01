from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from oxii.core.database import Base
from oxii.modules.accounts.models import utcnow

VALID_GRANT_STATUS_SQL = "status IN ('requested','granted','revoked')"
GRANT_LIFECYCLE_SQL = (
    "(status = 'granted' AND expires_at IS NOT NULL AND revoked_at IS NULL) "
    "OR (status = 'requested' AND expires_at IS NULL AND revoked_at IS NULL) "
    "OR (status = 'revoked' AND revoked_at IS NOT NULL)"
)


class SupportGrant(Base):
    __tablename__ = "support_grants"
    __table_args__ = (
        UniqueConstraint("request_id", name="uq_support_grants_request_id"),
        CheckConstraint(VALID_GRANT_STATUS_SQL, name="ck_support_grants_status_valid"),
        CheckConstraint(
            "support_actor_id IS NULL OR support_actor_id <> subject_user_id",
            name="ck_support_grants_actor_not_subject",
        ),
        CheckConstraint(GRANT_LIFECYCLE_SQL, name="ck_support_grants_lifecycle"),
        Index("ix_support_grants_subject_expires", "subject_user_id", "expires_at"),
        Index("ix_support_grants_tenant_status", "tenant_id", "status"),
        Index("ix_support_grants_actor_status", "support_actor_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    support_actor_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    subject_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    request_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    scope: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    reason: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="requested")
    owner_approval: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    decided_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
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


class AdministrativeAction(Base):
    __tablename__ = "administrative_actions"
    __table_args__ = (
        Index("ix_administrative_actions_target", "target_type", "target_id", "occurred_at"),
        Index("ix_administrative_actions_actor", "actor_user_id", "occurred_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    actor_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    action: Mapped[str] = mapped_column(String(120), nullable=False)
    target_type: Mapped[str] = mapped_column(String(100), nullable=False)
    target_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    reason: Mapped[str] = mapped_column(String(500), nullable=False)
    request_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    details: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now()
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now()
    )
