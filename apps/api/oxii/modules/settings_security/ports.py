from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.modules.settings_security.domain import (
    DEFAULT_POLICY_VERSION,
    ConsentDecision,
    ConsentPurpose,
)
from oxii.modules.settings_security.models import ConsentState


@dataclass(frozen=True)
class ConsentGateDecision:
    tenant_id: uuid.UUID
    purpose: ConsentPurpose
    decision: ConsentDecision
    allowed: bool
    policy_version: str
    version: int
    withdrawn_at: datetime | None


class ConsentEnforcementPort(Protocol):
    async def check_consent(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        purpose: ConsentPurpose,
    ) -> ConsentGateDecision: ...


class SqlConsentEnforcementGate:
    async def check_consent(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        purpose: ConsentPurpose,
    ) -> ConsentGateDecision:
        result = await session.execute(
            select(ConsentState).where(
                ConsentState.tenant_id == tenant_id,
                ConsentState.purpose == purpose.value,
            )
        )
        state = result.scalar_one_or_none()
        if state is None:
            return ConsentGateDecision(
                tenant_id=tenant_id,
                purpose=purpose,
                decision=ConsentDecision.GRANTED,
                allowed=True,
                policy_version=DEFAULT_POLICY_VERSION,
                version=1,
                withdrawn_at=None,
            )
        decision = ConsentDecision(state.decision)
        return ConsentGateDecision(
            tenant_id=tenant_id,
            purpose=purpose,
            decision=decision,
            allowed=decision is ConsentDecision.GRANTED,
            policy_version=state.policy_version,
            version=state.version,
            withdrawn_at=state.withdrawn_at,
        )
