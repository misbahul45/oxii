from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.modules.accounts.models import Tenant, User
from oxii.modules.foundation.models import FinancialTransaction, Order
from oxii.modules.workspace.models import WorkspaceRecord
from oxii.modules.workspaces.models import (
    BusinessOwnership,
    BusinessOwnershipConflict,
    WorkspaceMembership,
)

OWNER_COMPAT_ROLES = frozenset({"owner", "USER", "user"})


@dataclass(frozen=True)
class OwnershipClassification:
    status: str
    ownership: BusinessOwnership | None
    conflict_type: str | None
    candidate_tenant_ids: tuple[str, ...]
    details: dict[str, Any]


def _is_platform_admin_role(role: str) -> bool:
    return role.strip() == "ADMIN"


def is_owner_role(role: str) -> bool:
    return role in OWNER_COMPAT_ROLES


class BusinessOwnershipRepository:
    async def set_tenant_context(self, session: AsyncSession, tenant_id: uuid.UUID) -> None:
        await session.execute(
            text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
            {"tenant_id": str(tenant_id)},
        )

    async def lock_user(self, session: AsyncSession, user_id: uuid.UUID) -> User | None:
        result = await session.execute(select(User).where(User.id == user_id).with_for_update())
        return result.scalar_one_or_none()

    async def get_ownership_by_owner(
        self, session: AsyncSession, owner_user_id: uuid.UUID, *, for_update: bool = False
    ) -> BusinessOwnership | None:
        stmt = select(BusinessOwnership).where(BusinessOwnership.owner_user_id == owner_user_id)
        if for_update:
            stmt = stmt.with_for_update()
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_ownership_by_tenant(
        self, session: AsyncSession, tenant_id: uuid.UUID, *, for_update: bool = False
    ) -> BusinessOwnership | None:
        stmt = select(BusinessOwnership).where(BusinessOwnership.tenant_id == tenant_id)
        if for_update:
            stmt = stmt.with_for_update()
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_user_conflicts(
        self, session: AsyncSession, user_id: uuid.UUID
    ) -> list[BusinessOwnershipConflict]:
        result = await session.execute(
            select(BusinessOwnershipConflict)
            .where(BusinessOwnershipConflict.user_id == user_id)
            .order_by(BusinessOwnershipConflict.detected_at.desc())
        )
        return list(result.scalars().all())

    async def get_open_conflict(
        self, session: AsyncSession, *, user_id: uuid.UUID, conflict_type: str
    ) -> BusinessOwnershipConflict | None:
        result = await session.execute(
            select(BusinessOwnershipConflict)
            .where(
                BusinessOwnershipConflict.user_id == user_id,
                BusinessOwnershipConflict.conflict_type == conflict_type,
                BusinessOwnershipConflict.status == "quarantined",
            )
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def record_conflict(
        self,
        session: AsyncSession,
        *,
        user_id: uuid.UUID,
        conflict_type: str,
        candidate_tenant_ids: list[str],
        details: dict[str, Any],
    ) -> BusinessOwnershipConflict:
        existing = await self.get_open_conflict(
            session, user_id=user_id, conflict_type=conflict_type
        )
        if existing is not None:
            existing.candidate_tenant_ids = candidate_tenant_ids
            existing.details = details
            await session.flush()
            return existing
        entry = BusinessOwnershipConflict(
            id=uuid.uuid4(),
            user_id=user_id,
            conflict_type=conflict_type,
            candidate_tenant_ids=candidate_tenant_ids,
            details=details,
            status="quarantined",
            detected_at=datetime.now(UTC),
        )
        session.add(entry)
        await session.flush()
        return entry

    async def create_ownership(
        self,
        session: AsyncSession,
        *,
        tenant_id: uuid.UUID,
        owner_user_id: uuid.UUID,
        ownership_status: str = "verified",
        onboarding_status: str = "CONFIRMED",
        business_category: str = "retail",
        initial_version: int = 1,
    ) -> BusinessOwnership | None:
        now = datetime.now(UTC)
        stmt = (
            pg_insert(BusinessOwnership)
            .values(
                tenant_id=tenant_id,
                owner_user_id=owner_user_id,
                ownership_status=ownership_status,
                onboarding_status=onboarding_status,
                business_category=business_category,
                version=max(initial_version, 1),
                verified_at=now,
                created_at=now,
                updated_at=now,
            )
            .on_conflict_do_nothing()
        )
        await session.execute(stmt)
        existing = await self.get_ownership_by_owner(session, owner_user_id, for_update=True)
        if existing is not None:
            return existing
        tenant_owner = await self.get_ownership_by_tenant(session, tenant_id, for_update=True)
        if tenant_owner is not None and tenant_owner.owner_user_id != owner_user_id:
            return None
        raise RuntimeError("Failed to create or resolve business ownership")

    async def upsert_copilot_settings_timezone(
        self, session: AsyncSession, *, tenant_id: uuid.UUID, timezone: str
    ) -> None:
        await self.set_tenant_context(session, tenant_id)
        existing = await session.execute(
            select(WorkspaceRecord)
            .where(
                WorkspaceRecord.tenant_id == tenant_id,
                WorkspaceRecord.kind == "settings",
                WorkspaceRecord.id == tenant_id,
            )
            .with_for_update()
        )
        record = existing.scalar_one_or_none()
        if record is None:
            stmt = (
                pg_insert(WorkspaceRecord)
                .values(
                    tenant_id=tenant_id,
                    kind="settings",
                    id=tenant_id,
                    payload={"timezone": timezone},
                )
                .on_conflict_do_nothing(index_elements=["tenant_id", "kind", "id"])
            )
            await session.execute(stmt)
            record = (
                await session.execute(
                    select(WorkspaceRecord)
                    .where(
                        WorkspaceRecord.tenant_id == tenant_id,
                        WorkspaceRecord.kind == "settings",
                        WorkspaceRecord.id == tenant_id,
                    )
                    .with_for_update()
                )
            ).scalar_one_or_none()
            if record is None:
                raise RuntimeError("Failed to upsert copilot settings timezone")
        updated_payload = dict(record.payload or {})
        updated_payload["timezone"] = timezone
        record.payload = updated_payload
        await session.flush()

    async def count_rls_policies(self, session: AsyncSession) -> int:
        count = await session.scalar(
            text(
                "SELECT count(*) FROM pg_class c "
                "JOIN pg_namespace n ON n.oid = c.relnamespace "
                "WHERE n.nspname = current_schema() AND c.relrowsecurity"
            )
        )
        return int(count or 0)

    async def count_historical_records(
        self, session: AsyncSession, *, tenant_id: uuid.UUID
    ) -> tuple[int, int]:
        await self.set_tenant_context(session, tenant_id)
        orders_count = await session.scalar(
            select(func.count(Order.id)).where(Order.tenant_id == tenant_id)
        )
        tx_count = await session.scalar(
            select(func.count(FinancialTransaction.id)).where(
                FinancialTransaction.tenant_id == tenant_id
            )
        )
        return int(orders_count or 0), int(tx_count or 0)

    async def classify_and_sync_ownership(
        self, session: AsyncSession, *, user_id: uuid.UUID, persist: bool
    ) -> OwnershipClassification:
        user = (
            await self.lock_user(session, user_id) if persist else await session.get(User, user_id)
        )
        if user is None or user.status != "active":
            return OwnershipClassification(
                status="quarantined",
                ownership=None,
                conflict_type="ambiguous_ownership",
                candidate_tenant_ids=(),
                details={"reason": "inactive_or_missing_user"},
            )
        if _is_platform_admin_role(user.role):
            return OwnershipClassification(
                status="quarantined",
                ownership=None,
                conflict_type="ambiguous_ownership",
                candidate_tenant_ids=(),
                details={"reason": "platform_admin_not_business_owner"},
            )

        open_conflicts = [
            conflict
            for conflict in await self.list_user_conflicts(session, user.id)
            if conflict.status == "quarantined"
        ]
        if open_conflicts:
            primary = open_conflicts[0]
            return OwnershipClassification(
                status="quarantined",
                ownership=None,
                conflict_type=primary.conflict_type,
                candidate_tenant_ids=tuple(primary.candidate_tenant_ids),
                details=dict(primary.details),
            )

        existing = await self.get_ownership_by_owner(session, user.id)
        if existing is not None and (
            existing.ownership_status == "quarantined" or existing.tenant_id != user.tenant_id
        ):
            return OwnershipClassification(
                status="quarantined",
                ownership=existing,
                conflict_type="ambiguous_ownership",
                candidate_tenant_ids=(str(existing.tenant_id),),
                details={"reason": "ownership_quarantined"},
            )

        memberships = list(
            (
                await session.execute(
                    select(WorkspaceMembership, Tenant)
                    .join(Tenant, Tenant.id == WorkspaceMembership.tenant_id)
                    .where(
                        WorkspaceMembership.user_id == user.id,
                        Tenant.status == "active",
                    )
                    .order_by(WorkspaceMembership.created_at.asc())
                )
            ).all()
        )

        if memberships:
            active = [(m, t) for m, t in memberships if m.status == "active"]
            if len(active) > 1:
                candidates = [str(t.id) for _, t in active]
                details = {"reason": "multiple_active_memberships", "count": len(active)}
                if persist:
                    await self.record_conflict(
                        session,
                        user_id=user.id,
                        conflict_type="multi_business_owner",
                        candidate_tenant_ids=candidates,
                        details=details,
                    )
                return OwnershipClassification(
                    status="quarantined",
                    ownership=None,
                    conflict_type="multi_business_owner",
                    candidate_tenant_ids=tuple(candidates),
                    details=details,
                )
            if (
                not active
                or not is_owner_role(user.role)
                or active[0][0].role != user.role
                or active[0][1].id != user.tenant_id
            ):
                candidates = [str(t.id) for _, t in memberships]
                roles = sorted({m.role for m, _ in memberships})
                details = {"reason": "former_staff_not_promoted", "roles": roles}
                if persist:
                    await self.record_conflict(
                        session,
                        user_id=user.id,
                        conflict_type="former_staff_unpromoted",
                        candidate_tenant_ids=candidates,
                        details=details,
                    )
                return OwnershipClassification(
                    status="quarantined",
                    ownership=None,
                    conflict_type="former_staff_unpromoted",
                    candidate_tenant_ids=tuple(candidates),
                    details=details,
                )
            target_membership, target_tenant = active[0]
            other_owners = list(
                (
                    await session.execute(
                        select(WorkspaceMembership.user_id).where(
                            WorkspaceMembership.tenant_id == target_tenant.id,
                            WorkspaceMembership.status == "active",
                            WorkspaceMembership.role.in_(OWNER_COMPAT_ROLES),
                        )
                    )
                )
                .scalars()
                .all()
            )
            unique_owners = {str(uid) for uid in other_owners}
            if len(unique_owners) > 1:
                details = {
                    "reason": "multiple_active_owners_on_tenant",
                    "owner_count": len(unique_owners),
                    "tenant_id": str(target_tenant.id),
                }
                if persist:
                    await self.record_conflict(
                        session,
                        user_id=user.id,
                        conflict_type="multi_owner_tenant",
                        candidate_tenant_ids=[str(target_tenant.id)],
                        details=details,
                    )
                return OwnershipClassification(
                    status="quarantined",
                    ownership=None,
                    conflict_type="multi_owner_tenant",
                    candidate_tenant_ids=(str(target_tenant.id),),
                    details=details,
                )
            target_tenant_id = target_membership.tenant_id
            initial_version = max(target_tenant.version, 1)
        else:
            if not is_owner_role(user.role):
                details = {"reason": "non_owner_role_not_promoted", "role": user.role}
                if persist:
                    await self.record_conflict(
                        session,
                        user_id=user.id,
                        conflict_type="former_staff_unpromoted",
                        candidate_tenant_ids=[str(user.tenant_id)],
                        details=details,
                    )
                return OwnershipClassification(
                    status="quarantined",
                    ownership=None,
                    conflict_type="former_staff_unpromoted",
                    candidate_tenant_ids=(str(user.tenant_id),),
                    details=details,
                )
            home_tenant = await session.get(Tenant, user.tenant_id)
            if home_tenant is None or home_tenant.status != "active":
                if existing is not None:
                    return OwnershipClassification(
                        status="quarantined",
                        ownership=None,
                        conflict_type="ambiguous_ownership",
                        candidate_tenant_ids=(str(existing.tenant_id),),
                        details={"reason": "inactive_owned_tenant"},
                    )
                return OwnershipClassification(
                    status="unprovisioned",
                    ownership=None,
                    conflict_type=None,
                    candidate_tenant_ids=(),
                    details={},
                )
            if user.role == "USER":
                return OwnershipClassification(
                    status="quarantined",
                    ownership=None,
                    conflict_type="ambiguous_ownership",
                    candidate_tenant_ids=(str(home_tenant.id),),
                    details={"reason": "missing_user_membership"},
                )
            existing_membership_owners = list(
                (
                    await session.execute(
                        select(WorkspaceMembership.user_id).where(
                            WorkspaceMembership.tenant_id == home_tenant.id,
                            WorkspaceMembership.status == "active",
                            WorkspaceMembership.user_id != user.id,
                            WorkspaceMembership.role.in_(OWNER_COMPAT_ROLES),
                        )
                    )
                )
                .scalars()
                .all()
            )
            if existing_membership_owners:
                details = {
                    "reason": "tenant_has_active_membership_owner",
                    "owner_count": len({str(uid) for uid in existing_membership_owners}) + 1,
                    "tenant_id": str(home_tenant.id),
                }
                if persist:
                    await self.record_conflict(
                        session,
                        user_id=user.id,
                        conflict_type="multi_owner_tenant",
                        candidate_tenant_ids=[str(home_tenant.id)],
                        details=details,
                    )
                return OwnershipClassification(
                    status="quarantined",
                    ownership=None,
                    conflict_type="multi_owner_tenant",
                    candidate_tenant_ids=(str(home_tenant.id),),
                    details=details,
                )
            target_tenant_id = home_tenant.id
            initial_version = max(home_tenant.version, 1)

        if existing is not None:
            return OwnershipClassification(
                status="verified",
                ownership=existing,
                conflict_type=None,
                candidate_tenant_ids=(str(existing.tenant_id),),
                details={},
            )
        tenant_taken = await self.get_ownership_by_tenant(session, target_tenant_id)
        if tenant_taken is not None and tenant_taken.owner_user_id != user.id:
            details = {
                "reason": "tenant_already_owned",
                "tenant_id": str(target_tenant_id),
            }
            if persist:
                await self.record_conflict(
                    session,
                    user_id=user.id,
                    conflict_type="multi_owner_tenant",
                    candidate_tenant_ids=[str(target_tenant_id)],
                    details=details,
                )
            return OwnershipClassification(
                status="quarantined",
                ownership=None,
                conflict_type="multi_owner_tenant",
                candidate_tenant_ids=(str(target_tenant_id),),
                details=details,
            )

        if not persist:
            return OwnershipClassification(
                status="verified",
                ownership=None,
                conflict_type=None,
                candidate_tenant_ids=(str(target_tenant_id),),
                details={},
            )

        ownership = await self.create_ownership(
            session,
            tenant_id=target_tenant_id,
            owner_user_id=user.id,
            ownership_status="verified",
            onboarding_status="CONFIRMED",
            initial_version=initial_version,
        )
        if ownership is None:
            details = {
                "reason": "tenant_ownership_race_lost",
                "tenant_id": str(target_tenant_id),
            }
            await self.record_conflict(
                session,
                user_id=user.id,
                conflict_type="multi_owner_tenant",
                candidate_tenant_ids=[str(target_tenant_id)],
                details=details,
            )
            return OwnershipClassification(
                status="quarantined",
                ownership=None,
                conflict_type="multi_owner_tenant",
                candidate_tenant_ids=(str(target_tenant_id),),
                details=details,
            )
        return OwnershipClassification(
            status="verified",
            ownership=ownership,
            conflict_type=None,
            candidate_tenant_ids=(str(target_tenant_id),),
            details={},
        )
