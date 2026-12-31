from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, datetime
from typing import Literal

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from oxii.core.config import AppEnv, get_settings
from oxii.core.security import hash_password, verify_password
from oxii.modules.accounts.models import Tenant, User
from oxii.modules.auth import repository as repo
from oxii.modules.auth.schemas import PublicUser, RegistrationRequest
from oxii.modules.workspaces.models import BusinessOwnership, WorkspaceMembership


async def provision_local_account(
    session: AsyncSession, *, role: Literal["ADMIN", "USER"], email: str, password: str
) -> PublicUser:
    if get_settings().app_env not in {AppEnv.DEVELOPMENT, AppEnv.TEST}:
        raise RuntimeError("Local provisioning is disabled")
    if session.get_bind().engine.url.host not in {"postgres", "localhost", "127.0.0.1", "::1"}:
        raise RuntimeError("Local provisioning requires a local database")
    if role not in {"ADMIN", "USER"} or not password.strip():
        raise ValueError("Invalid local account")
    credentials = RegistrationRequest(email=email, password=password)
    await session.execute(text("SELECT pg_advisory_xact_lock(hashtext('oxii.local.accounts'))"))
    user = await repo.get_user_by_email(session, credentials.email)
    user_id = user.id if user else uuid.uuid4()
    slug = repo.PLATFORM_SLUG if role == "ADMIN" else f"local-user-{user_id.hex}"
    tenant = await repo.get_tenant_by_slug(session, slug)
    if user is not None and (
        tenant is None
        or user.tenant_id != tenant.id
        or user.role != role
        or user.status != "active"
        or user.email_verified_at is None
        or not await asyncio.to_thread(verify_password, password, user.password_hash)
    ):
        raise ValueError("Existing local account does not match")
    if tenant is None:
        tenant = Tenant(name="OXII Platform" if role == "ADMIN" else "Local business", slug=slug)
        session.add(tenant)
        await session.flush()
    if tenant.status != "active":
        raise ValueError("Inactive tenant")
    if role == "ADMIN" and not await repo.platform_is_isolated(session, tenant.id):
        raise ValueError("Platform tenant is not isolated")
    if user is None:
        user = User(
            id=user_id,
            tenant_id=tenant.id,
            email=credentials.email,
            password_hash=await asyncio.to_thread(hash_password, password),
            role=role,
            status="active",
            email_verified_at=datetime.now(UTC),
        )
        session.add(user)
        await session.flush()
        if role == "USER":
            session.add(WorkspaceMembership(tenant_id=tenant.id, user_id=user.id, role="USER"))
            session.add(BusinessOwnership(tenant_id=tenant.id, owner_user_id=user.id))
            await session.flush()
    if role == "USER":
        business = await session.get(BusinessOwnership, tenant.id)
        if business is None or business.owner_user_id != user.id:
            raise ValueError("Local business ownership does not match")
    return PublicUser(id=user.id, tenant_id=tenant.id, email=user.email, role=user.role)
