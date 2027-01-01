from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.errors import (
    AppError,
    ErrorCode,
    ForbiddenError,
    IdempotencyConflictError,
    NotFoundError,
)
from oxii.core.security import Identity
from oxii.modules.accounts.models import User
from oxii.modules.administration import repository as admin_repo
from oxii.modules.administration.domain import SUPPORT_ACCESS_PURPOSE
from oxii.modules.administration.models import SupportGrant
from oxii.modules.audit.repository import create_audit_log
from oxii.modules.support import repository as repo
from oxii.modules.support.domain import (
    ACCESS_REQUEST_OPERATION,
    ACCESS_REQUESTED_EVENT,
    MAX_REASON_LENGTH,
    OPEN_OPERATION,
    REDACT_OPERATION,
    REPLY_OPERATION,
    SUPPORT_OPEN_EVENT,
    SUPPORT_TICKET_REDACTED_EVENT,
    TICKET_REPLY_EVENT,
    TICKET_STATUS_OPEN,
    contains_secret,
    find_secrets,
    normalize_idempotency_key,
    normalize_incident_code,
    redact_text,
    request_hash,
    sanitize_attachment_name,
    tracking_number,
)
from oxii.modules.support.models import SupportMessage, SupportRequest
from oxii.modules.support.schemas import (
    AccessRequestBody,
    AccessRequestData,
    AdminTicketDetailData,
    AdminTicketListData,
    AdminTicketListItem,
    OpenSupportRequestBody,
    RedactionData,
    RedactTicketBody,
    SupportMessageData,
    SupportRequestData,
    SupportRequestListData,
    SupportRequestListItem,
    SupportTicketDetailData,
    TicketReplyBody,
    TicketReplyData,
)

REJECTED_CONTENT_MESSAGE = (
    "Lampiran atau isi tiket mengandung rahasia; tiket tidak dibuka dan tidak ada perubahan"
)
UNSAFE_CONTENT_MESSAGE = (
    "Rahasia masih ada pada lampiran atau isi tiket; tidak ada perubahan yang disimpan"
)


def _validation_error(message: str) -> AppError:
    return AppError(ErrorCode.VALIDATION_ERROR, message, 422)


def granted_scope(
    grants: list[SupportGrant],
) -> dict[tuple[uuid.UUID, uuid.UUID, uuid.UUID], SupportGrant]:
    result = {}
    for grant in grants:
        if not admin_repo.owner_approval_granted(grant) or not isinstance(grant.scope, dict):
            continue
        ids = grant.scope.get("ticket_ids")
        if grant.scope.get("resource") != "support_tickets" or not isinstance(ids, list):
            continue
        for item in ids:
            try:
                ticket_id = uuid.UUID(str(item))
            except ValueError:
                continue
            result[grant.tenant_id, grant.subject_user_id, ticket_id] = grant
    return result


class SupportService:
    def __init__(self, *, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def _require_verified_user(self, session: AsyncSession, *, identity: Identity) -> User:
        if identity.role != "USER":
            raise ForbiddenError("Verified USER account required")
        user = await session.get(User, identity.user_id)
        if (
            user is None
            or user.status != "active"
            or user.email_verified_at is None
            or user.tenant_id != identity.tenant_id
        ):
            raise ForbiddenError("Verified USER account required")
        return user

    async def _require_admin(self, identity: Identity) -> None:
        if identity.role != "ADMIN":
            raise ForbiddenError("Platform ADMIN access required")

    async def _active_grant_for_ticket(
        self, session: AsyncSession, *, identity: Identity, ticket: SupportRequest
    ) -> SupportGrant:
        now = datetime.now(UTC)
        grants = await admin_repo.list_active_grants_for_actor(
            session, actor_id=identity.user_id, now=now
        )
        grant = granted_scope(grants).get((ticket.tenant_id, ticket.requester_user_id, ticket.id))
        if grant:
            return grant
        raise ForbiddenError("Akses dukungan terbatas tidak aktif untuk tiket ini")

    async def _audit_grant_usage(
        self,
        session: AsyncSession,
        *,
        identity: Identity,
        grant: SupportGrant,
        action: str,
        ticket_id: uuid.UUID | None,
        correlation_id: str,
    ) -> None:
        await create_audit_log(
            session,
            tenant_id=identity.tenant_id,
            user_id=identity.user_id,
            action=action,
            resource_type="support_grant",
            resource_id=str(grant.id),
            details={
                "grant_id": str(grant.id),
                "ticket_id": str(ticket_id) if ticket_id is not None else None,
                "correlation_id": correlation_id,
            },
        )

    async def open_request(
        self,
        *,
        identity: Identity,
        body: OpenSupportRequestBody,
        idempotency_key: str,
        correlation_id: str,
    ) -> SupportRequestData:
        try:
            key = normalize_idempotency_key(idempotency_key)
            incident = normalize_incident_code(body.incident_code)
            attachment_names = [sanitize_attachment_name(a.name) for a in body.attachments]
        except ValueError as exc:
            raise _validation_error(str(exc)) from exc

        scanned = [body.subject, body.description, *attachment_names]
        scanned.extend(a.content for a in body.attachments)
        if any(contains_secret(text) for text in scanned):
            raise _validation_error(REJECTED_CONTENT_MESSAGE)

        digest = request_hash(
            OPEN_OPERATION,
            incident,
            body.category.value,
            body.subject,
            body.description,
            *[f"{a.name}\x1f{a.content}" for a in body.attachments],
            body.support_access_reason or "",
        )
        async with self._session_factory() as session, session.begin():
            await self._require_verified_user(session, identity=identity)
            existing = await repo.get_idempotency_record(
                session,
                tenant_id=identity.tenant_id,
                operation=OPEN_OPERATION,
                idempotency_key=key,
            )
            if existing is not None:
                if existing.request_hash != digest:
                    raise IdempotencyConflictError()
                return SupportRequestData.model_validate(existing.response_body).model_copy(
                    update={"replayed": True}
                )
            if (
                await repo.get_request_by_incident_code(session, incident_code=incident)
            ) is not None:
                raise AppError(ErrorCode.VERSION_CONFLICT, "incident_code sudah digunakan", 409)

            now = datetime.now(UTC)
            request = SupportRequest(
                tenant_id=identity.tenant_id,
                requester_user_id=identity.user_id,
                category=body.category.value,
                status=TICKET_STATUS_OPEN,
                incident_code=incident,
                subject=body.subject,
                description=body.description,
                attachments=attachment_names or None,
                version=1,
                opened_at=now,
            )
            await repo.create_request(session, request)
            if body.support_access_reason:
                await admin_repo.create_grant(
                    session,
                    SupportGrant(
                        tenant_id=identity.tenant_id,
                        support_actor_id=None,
                        subject_user_id=identity.user_id,
                        request_id=uuid.uuid4(),
                        scope={"resource": "support_tickets", "ticket_ids": [str(request.id)]},
                        reason=body.support_access_reason[:MAX_REASON_LENGTH],
                        status="requested",
                        owner_approval={
                            "approved": True,
                            "by_user_id": str(identity.user_id),
                            "purpose": SUPPORT_ACCESS_PURPOSE,
                            "at": now.isoformat(),
                        },
                    ),
                )
            data = SupportRequestData(
                request_id=str(request.id),
                ticket_id=str(request.id),
                tracking_number=tracking_number(request.id),
                incident_code=incident,
                category=body.category.value,
                status=TICKET_STATUS_OPEN,
                subject=body.subject,
                version=1,
                opened_at=now,
                created_at=request.created_at,
                event=SUPPORT_OPEN_EVENT,
                replayed=False,
            )
            await repo.save_idempotency_record(
                session,
                tenant_id=identity.tenant_id,
                operation=OPEN_OPERATION,
                idempotency_key=key,
                request_hash=digest,
                response_status=200,
                response_body=data.model_dump(mode="json"),
            )
            await create_audit_log(
                session,
                tenant_id=identity.tenant_id,
                user_id=identity.user_id,
                action="support.opened",
                resource_type="support_request",
                resource_id=str(request.id),
                details={
                    "incident_code": incident,
                    "category": body.category.value,
                    "correlation_id": correlation_id,
                    "event": SUPPORT_OPEN_EVENT,
                },
            )
        return data

    async def list_requests(
        self,
        *,
        identity: Identity,
        limit: int = 50,
        offset: int = 0,
    ) -> SupportRequestListData:
        async with self._session_factory() as session:
            await self._require_verified_user(session, identity=identity)
            requests = await repo.list_requests(
                session,
                tenant_id=identity.tenant_id,
                requester_user_id=identity.user_id,
                limit=limit,
                offset=offset,
            )
            total = await repo.count_requests(
                session, tenant_id=identity.tenant_id, requester_user_id=identity.user_id
            )
            items: list[SupportRequestListItem] = []
            for request in requests:
                items.append(
                    SupportRequestListItem(
                        request_id=str(request.id),
                        ticket_id=str(request.id),
                        tracking_number=tracking_number(request.id),
                        incident_code=request.incident_code,
                        category=request.category,
                        status=request.status,
                        subject=request.subject,
                        version=request.version,
                        opened_at=request.opened_at,
                        created_at=request.created_at,
                        message_count=await repo.count_messages(session, request_id=request.id),
                        redacted=request.redacted_summary is not None,
                    )
                )
        return SupportRequestListData(items=items, total=total)

    async def get_ticket(self, *, identity: Identity, request_id: str) -> SupportTicketDetailData:
        try:
            ticket_uuid = uuid.UUID(request_id)
        except ValueError as exc:
            raise NotFoundError() from exc
        async with self._session_factory() as session:
            await self._require_verified_user(session, identity=identity)
            request = await repo.get_request_locked(
                session, tenant_id=identity.tenant_id, request_id=ticket_uuid
            )
            if request is None or request.requester_user_id != identity.user_id:
                raise NotFoundError()
            return await self._detail(session, request)

    async def _detail(
        self, session: AsyncSession, request: SupportRequest
    ) -> SupportTicketDetailData:
        messages = await repo.list_messages(
            session, tenant_id=request.tenant_id, request_id=request.id
        )
        return SupportTicketDetailData(
            request_id=str(request.id),
            ticket_id=str(request.id),
            tracking_number=tracking_number(request.id),
            incident_code=request.incident_code,
            category=request.category,
            status=request.status,
            subject=request.subject,
            description=request.description,
            redacted_summary=request.redacted_summary,
            version=request.version,
            opened_at=request.opened_at,
            closed_at=request.closed_at,
            created_at=request.created_at,
            messages=[
                SupportMessageData(
                    message_id=str(message.id),
                    author_role=message.author_role,
                    author_user_id=str(message.author_user_id),
                    body=message.body,
                    attachments=list(message.attachments or []),
                    created_at=message.created_at,
                )
                for message in messages
            ],
        )

    async def redact_ticket(
        self,
        *,
        identity: Identity,
        ticket_id: str,
        body: RedactTicketBody,
        idempotency_key: str,
        correlation_id: str,
    ) -> RedactionData:
        try:
            key = normalize_idempotency_key(idempotency_key)
            ticket_uuid = uuid.UUID(ticket_id)
        except ValueError as exc:
            raise _validation_error("ticket_id tidak valid") from exc
        digest = request_hash(
            REDACT_OPERATION, str(ticket_uuid), tuple(body.targets), body.redacted_summary
        )
        async with self._session_factory() as session, session.begin():
            await self._require_verified_user(session, identity=identity)
            existing = await repo.get_idempotency_record(
                session,
                tenant_id=identity.tenant_id,
                operation=REDACT_OPERATION,
                idempotency_key=key,
            )
            if existing is not None:
                if existing.request_hash != digest:
                    raise IdempotencyConflictError()
                return RedactionData.model_validate(existing.response_body).model_copy(
                    update={"replayed": True}
                )
            request = await repo.get_request_locked(
                session, tenant_id=identity.tenant_id, request_id=ticket_uuid
            )
            if request is None or request.requester_user_id != identity.user_id:
                raise NotFoundError()

            targets = set(body.targets)
            new_description = (
                redact_text(request.description)
                if "description" in targets
                else request.description
            )
            current_attachments = list(request.attachments or [])
            new_attachments = (
                [sanitize_attachment_name(name) for name in current_attachments]
                if "attachments" in targets
                else current_attachments
            )
            summary = body.redacted_summary
            message_bodies = await repo.list_message_bodies(
                session, tenant_id=identity.tenant_id, request_id=ticket_uuid
            )
            remaining: list[tuple[str, str]] = []
            for text in [new_description, summary, *new_attachments, *message_bodies]:
                remaining.extend(find_secrets(text))
            if remaining:
                raise _validation_error(UNSAFE_CONTENT_MESSAGE)

            now = datetime.now(UTC)
            request.description = new_description
            request.attachments = new_attachments or None
            request.redacted_summary = summary
            await repo.touch_request_version(session, request, now=now)
            data = RedactionData(
                ticket_id=str(request.id),
                status=request.status,
                version=request.version,
                redacted_summary=summary,
                targets=sorted(targets),
                event=SUPPORT_TICKET_REDACTED_EVENT,
                replayed=False,
            )
            await repo.save_idempotency_record(
                session,
                tenant_id=identity.tenant_id,
                operation=REDACT_OPERATION,
                idempotency_key=key,
                request_hash=digest,
                response_status=200,
                response_body=data.model_dump(mode="json"),
            )
            await create_audit_log(
                session,
                tenant_id=identity.tenant_id,
                user_id=identity.user_id,
                action="support.redacted",
                resource_type="support_request",
                resource_id=str(request.id),
                details={
                    "targets": sorted(targets),
                    "correlation_id": correlation_id,
                    "event": SUPPORT_TICKET_REDACTED_EVENT,
                },
            )
        return data

    async def create_access_request(
        self,
        *,
        identity: Identity,
        body: AccessRequestBody,
        idempotency_key: str,
        correlation_id: str,
    ) -> AccessRequestData:
        try:
            key = normalize_idempotency_key(idempotency_key)
            ticket_uuid = uuid.UUID(body.ticket_id)
        except ValueError as exc:
            raise _validation_error("ticket_id tidak valid") from exc
        digest = request_hash(ACCESS_REQUEST_OPERATION, str(ticket_uuid), body.reason)
        async with self._session_factory() as session, session.begin():
            await self._require_verified_user(session, identity=identity)
            existing = await repo.get_idempotency_record(
                session,
                tenant_id=identity.tenant_id,
                operation=ACCESS_REQUEST_OPERATION,
                idempotency_key=key,
            )
            if existing is not None:
                if existing.request_hash != digest:
                    raise IdempotencyConflictError()
                return AccessRequestData.model_validate(existing.response_body).model_copy(
                    update={"replayed": True}
                )
            request = await repo.get_request_locked(
                session, tenant_id=identity.tenant_id, request_id=ticket_uuid
            )
            if request is None or request.requester_user_id != identity.user_id:
                raise NotFoundError()
            pending = await admin_repo.list_grants(session, status="requested", limit=100)
            for grant in pending:
                scope = grant.scope if isinstance(grant.scope, dict) else {}
                ticket_ids = scope.get("ticket_ids") or []
                if (
                    grant.tenant_id == identity.tenant_id
                    and grant.subject_user_id == identity.user_id
                    and str(ticket_uuid) in [str(item) for item in ticket_ids]
                ):
                    raise AppError(
                        ErrorCode.VERSION_CONFLICT,
                        "Permintaan akses untuk tiket ini sudah ada",
                        409,
                    )
            now = datetime.now(UTC)
            grant = await admin_repo.create_grant(
                session,
                SupportGrant(
                    tenant_id=identity.tenant_id,
                    support_actor_id=None,
                    subject_user_id=identity.user_id,
                    request_id=uuid.uuid4(),
                    scope={"resource": "support_tickets", "ticket_ids": [str(ticket_uuid)]},
                    reason=body.reason[:MAX_REASON_LENGTH],
                    status="requested",
                    owner_approval={
                        "approved": True,
                        "by_user_id": str(identity.user_id),
                        "purpose": SUPPORT_ACCESS_PURPOSE,
                        "at": now.isoformat(),
                    },
                ),
            )
            data = AccessRequestData(
                grant_id=str(grant.id),
                request_id=str(grant.request_id),
                ticket_id=str(ticket_uuid),
                status=grant.status,
                reason=grant.reason,
                owner_approved=True,
                event=ACCESS_REQUESTED_EVENT,
                replayed=False,
            )
            await repo.save_idempotency_record(
                session,
                tenant_id=identity.tenant_id,
                operation=ACCESS_REQUEST_OPERATION,
                idempotency_key=key,
                request_hash=digest,
                response_status=200,
                response_body=data.model_dump(mode="json"),
            )
            await create_audit_log(
                session,
                tenant_id=identity.tenant_id,
                user_id=identity.user_id,
                action="support.access_requested",
                resource_type="support_grant",
                resource_id=str(grant.id),
                details={
                    "ticket_id": str(ticket_uuid),
                    "correlation_id": correlation_id,
                    "event": ACCESS_REQUESTED_EVENT,
                },
            )
        return data

    async def admin_list_tickets(
        self,
        *,
        identity: Identity,
        correlation_id: str,
        limit: int = 100,
        offset: int = 0,
    ) -> AdminTicketListData:
        await self._require_admin(identity)
        async with self._session_factory() as session, session.begin():
            now = datetime.now(UTC)
            grants = await admin_repo.list_active_grants_for_actor(
                session, actor_id=identity.user_id, now=now
            )
            scope = granted_scope(grants)
            tickets, total = await repo.granted_tickets(
                session, scope=list(scope), limit=limit, offset=offset
            )
            items = [
                AdminTicketListItem(
                    request_id=str(ticket.id),
                    ticket_id=str(ticket.id),
                    tracking_number=tracking_number(ticket.id),
                    incident_code=ticket.incident_code,
                    tenant_id=str(ticket.tenant_id),
                    category=ticket.category,
                    status=ticket.status,
                    subject=ticket.subject,
                    opened_at=ticket.opened_at,
                    message_count=await repo.count_messages(session, request_id=ticket.id),
                )
                for ticket in tickets
            ]
            for ticket in tickets:
                await self._audit_grant_usage(
                    session,
                    identity=identity,
                    grant=scope[ticket.tenant_id, ticket.requester_user_id, ticket.id],
                    action="support.tickets_listed",
                    ticket_id=ticket.id,
                    correlation_id=correlation_id,
                )
        return AdminTicketListData(items=items, total=total)

    async def admin_get_ticket(
        self, *, identity: Identity, ticket_id: str, correlation_id: str
    ) -> AdminTicketDetailData:
        await self._require_admin(identity)
        try:
            ticket_uuid = uuid.UUID(ticket_id)
        except ValueError as exc:
            raise NotFoundError() from exc
        async with self._session_factory() as session, session.begin():
            ticket = await repo.get_request_by_id(session, request_id=ticket_uuid)
            if ticket is None:
                raise NotFoundError()
            grant = await self._active_grant_for_ticket(session, identity=identity, ticket=ticket)
            await self._audit_grant_usage(
                session,
                identity=identity,
                grant=grant,
                action="support.ticket_read",
                ticket_id=ticket.id,
                correlation_id=correlation_id,
            )
            detail = await self._detail(session, ticket)
        return AdminTicketDetailData(
            **detail.model_dump(),
            tenant_id=str(ticket.tenant_id),
            requester_user_id=str(ticket.requester_user_id),
        )

    async def admin_reply(
        self,
        *,
        identity: Identity,
        ticket_id: str,
        body: TicketReplyBody,
        idempotency_key: str,
        correlation_id: str,
    ) -> TicketReplyData:
        await self._require_admin(identity)
        try:
            key = normalize_idempotency_key(idempotency_key)
            ticket_uuid = uuid.UUID(ticket_id)
            attachment_names = [sanitize_attachment_name(a.name) for a in body.attachments]
        except ValueError as exc:
            raise _validation_error(str(exc)) from exc
        scanned = [body.body, *attachment_names, *(a.content for a in body.attachments)]
        if any(contains_secret(text) for text in scanned):
            raise _validation_error(
                "Balasan atau lampiran mengandung rahasia; balasan ditolak dan lampiran disaring"
            )
        digest = request_hash(
            REPLY_OPERATION,
            str(ticket_uuid),
            body.body,
            *[f"{a.name}\x1f{a.content}" for a in body.attachments],
        )
        async with self._session_factory() as session, session.begin():
            ticket = await session.get(SupportRequest, ticket_uuid, with_for_update=True)
            if ticket is None:
                raise NotFoundError()
            grant = await self._active_grant_for_ticket(session, identity=identity, ticket=ticket)
            existing = await repo.get_idempotency_record(
                session,
                tenant_id=ticket.tenant_id,
                operation=REPLY_OPERATION,
                idempotency_key=key,
            )
            if existing is not None:
                if existing.request_hash != digest:
                    raise IdempotencyConflictError()
                return TicketReplyData.model_validate(existing.response_body).model_copy(
                    update={"replayed": True}
                )
            now = datetime.now(UTC)
            message = await repo.add_message(
                session,
                SupportMessage(
                    tenant_id=ticket.tenant_id,
                    request_id=ticket.id,
                    author_user_id=identity.user_id,
                    author_role="ADMIN",
                    body=body.body,
                    attachments=attachment_names or None,
                ),
            )
            await repo.touch_request_version(session, ticket, now=now)
            data = TicketReplyData(
                ticket_id=str(ticket.id),
                message_id=str(message.id),
                author_role="ADMIN",
                status=ticket.status,
                version=ticket.version,
                event=TICKET_REPLY_EVENT,
                replayed=False,
            )
            await repo.save_idempotency_record(
                session,
                tenant_id=ticket.tenant_id,
                operation=REPLY_OPERATION,
                idempotency_key=key,
                request_hash=digest,
                response_status=200,
                response_body=data.model_dump(mode="json"),
            )
            await self._audit_grant_usage(
                session,
                identity=identity,
                grant=grant,
                action="support.ticket_replied",
                ticket_id=ticket.id,
                correlation_id=correlation_id,
            )
            await create_audit_log(
                session,
                tenant_id=ticket.tenant_id,
                user_id=identity.user_id,
                action="support.replied",
                resource_type="support_request",
                resource_id=str(ticket.id),
                details={
                    "message_id": str(message.id),
                    "correlation_id": correlation_id,
                    "event": TICKET_REPLY_EVENT,
                },
            )
        return data
