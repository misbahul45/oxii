import hashlib
import hmac
from datetime import UTC, datetime
from uuid import UUID, uuid4

from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.errors import (
    AppError,
    ConfigError,
    ErrorCode,
    IdempotencyConflictError,
    NotFoundError,
    VersionConflictError,
)
from oxii.core.security import Identity
from oxii.modules.billing import repository
from oxii.modules.billing.models import InvoiceRecord, PaymentRecord
from oxii.modules.billing.schemas import (
    CheckoutPending,
    CheckoutRequest,
    CheckoutResult,
    InvoiceDetail,
    InvoiceList,
    InvoiceView,
    PaymentList,
    PaymentView,
    Plan,
    WebhookPayload,
    WebhookResult,
)
from oxii.modules.billing.service import _transition

SIGNATURE_TOLERANCE_SECONDS = 300
SIGNATURE_HEADER = "x-payment-signature"


def verify_webhook_signature(
    *, secret: str, signature: str | None, raw_body: bytes, now: datetime
) -> int:
    if not secret:
        raise ConfigError("The payment webhook secret is not configured")
    if not signature:
        raise AppError(ErrorCode.INVALID_SIGNATURE, "Missing X-Payment-Signature header", 401)
    fields: dict[str, str] = {}
    for part in signature.split(","):
        name, separator, value = part.strip().partition("=")
        if separator:
            fields[name] = value
    timestamp_text = fields.get("t", "")
    digest = fields.get("v1", "")
    if not timestamp_text.isdigit() or not digest:
        raise AppError(ErrorCode.INVALID_SIGNATURE, "Malformed X-Payment-Signature header", 401)
    timestamp = int(timestamp_text)
    if abs(now.timestamp() - timestamp) > SIGNATURE_TOLERANCE_SECONDS:
        raise AppError(ErrorCode.INVALID_SIGNATURE, "The payment signature has expired", 401)
    signed_payload = f"{timestamp_text}.".encode() + raw_body
    expected = hmac.new(secret.encode(), signed_payload, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, digest):
        raise AppError(ErrorCode.INVALID_SIGNATURE, "Invalid payment signature", 401)
    return timestamp


def invoice_view(record: InvoiceRecord) -> InvoiceView:
    return InvoiceView(
        invoice_id=record.id,
        subscription_id=record.subscription_id,
        provider=record.provider,
        provider_invoice_id=record.provider_invoice_id,
        amount=record.amount,
        currency="IDR",
        status=record.status,
        plan_id=record.plan_id,
        plan_version=record.plan_version,
        period_start=record.period_start,
        period_end=record.period_end,
        issued_at=record.issued_at,
        paid_at=record.paid_at,
    )


def payment_view(record: PaymentRecord) -> PaymentView:
    return PaymentView(
        payment_id=record.id,
        invoice_id=record.invoice_id,
        provider=record.provider,
        provider_payment_id=record.provider_payment_id,
        amount=record.amount,
        currency="IDR",
        status=record.status,
        recorded_at=record.recorded_at,
    )


def checkout_result(record: InvoiceRecord) -> CheckoutResult:
    return CheckoutResult(
        invoice=invoice_view(record),
        checkout=CheckoutPending(
            provider=record.provider,
            provider_invoice_id=record.provider_invoice_id,
            status="PENDING",
        ),
    )


class PaymentService:
    def __init__(
        self, factory: async_sessionmaker[AsyncSession], actor: Identity, provider: str
    ) -> None:
        self.factory = factory
        self.actor = actor
        self.provider = provider

    async def checkout(self, request: CheckoutRequest, key: str, request_id: str) -> CheckoutResult:
        try:
            key = str(UUID(key))
        except ValueError as exc:
            raise AppError(ErrorCode.VALIDATION_ERROR, "Use a UUID idempotency key", 422) from exc
        key_hash = hashlib.sha256(key.encode()).hexdigest()
        request_hash = hashlib.sha256(request.model_dump_json().encode()).hexdigest()
        async with self.factory.begin() as db:
            business_id = await repository.require_business(db, self.actor)
            await repository.lock_business(db, business_id)
            await repository.lock_live_session(db, self.actor)
            await repository.require_business(db, self.actor)
            saved = await repository.invoice_replay(db, business_id, key_hash)
            if saved is not None:
                if saved.request_hash != request_hash:
                    raise IdempotencyConflictError()
                return checkout_result(saved)
            subscription = await repository.subscription_by_id(
                db, business_id, request.subscription_id, lock=True
            )
            if subscription is None:
                raise NotFoundError()
            if subscription.status != "PENDING_PAYMENT":
                raise VersionConflictError("Only a period waiting for payment can be checked out")
            existing = await repository.open_invoice_for_subscription(
                db, business_id, subscription.id
            )
            if existing is not None:
                return checkout_result(existing)
            plan_record = await repository.plan_revision(
                db, subscription.plan_id, subscription.plan_version
            )
            plan = Plan.model_validate(plan_record.snapshot)
            now = datetime.now(UTC)
            invoice = InvoiceRecord(
                id=uuid4(),
                business_id=business_id,
                subscription_id=subscription.id,
                subscription_version=subscription.version,
                provider=self.provider,
                provider_invoice_id=f"{self.provider}-{uuid4().hex}",
                amount=plan.price.amount,
                currency="IDR",
                status="OPEN",
                plan_id=plan.plan_id,
                plan_version=subscription.plan_version,
                period_start=subscription.period_start,
                period_end=subscription.period_end,
                actor_account_id=self.actor.user_id,
                reason=f"Checkout for {plan.code}",
                request_id=request_id,
                key_hash=key_hash,
                request_hash=request_hash,
                issued_at=now,
            )
            db.add(invoice)
            return checkout_result(invoice)

    async def invoices(self) -> InvoiceList:
        async with self.factory.begin() as db:
            business_id = await repository.require_business(db, self.actor)
            rows = await repository.list_invoices(db, business_id)
            return InvoiceList(items=[invoice_view(row) for row in rows])

    async def invoice_detail(self, invoice_id: UUID) -> InvoiceDetail:
        async with self.factory.begin() as db:
            business_id = await repository.require_business(db, self.actor)
            record = await repository.invoice_by_id(db, business_id, invoice_id)
            if record is None:
                raise NotFoundError()
            payments = await repository.payments_for_invoice(db, record.id)
            return InvoiceDetail(
                **invoice_view(record).model_dump(),
                payments=[payment_view(p) for p in payments],
            )

    async def payments(self) -> PaymentList:
        async with self.factory.begin() as db:
            business_id = await repository.require_business(db, self.actor)
            rows = await repository.list_payments(db, business_id)
            return PaymentList(items=[payment_view(row) for row in rows])


async def apply_webhook(
    factory: async_sessionmaker[AsyncSession],
    *,
    secret: str,
    signature: str | None,
    raw_body: bytes,
) -> WebhookResult:
    now = datetime.now(UTC)
    verify_webhook_signature(secret=secret, signature=signature, raw_body=raw_body, now=now)
    try:
        payload = WebhookPayload.model_validate_json(raw_body)
    except ValidationError as exc:
        raise AppError(ErrorCode.VALIDATION_ERROR, "Invalid payment webhook body", 422) from exc
    payload_hash = hashlib.sha256(raw_body).hexdigest()
    async with factory.begin() as db:
        event = await repository.claim_webhook_event(
            db,
            provider=payload.provider,
            event_id=payload.event_id,
            event_type=payload.type,
            payload_hash=payload_hash,
            received_at=now,
        )
        if event is None:
            return WebhookResult(status="duplicate")
        invoice = await repository.invoice_by_provider(
            db, payload.provider, payload.invoice_id, lock=True
        )
        if invoice is None or invoice.status == "VOID":
            event.outcome = "IGNORED"
            event.processed_at = now
            return WebhookResult(status="ignored")
        if (
            payload.amount != invoice.amount
            or payload.currency != invoice.currency
            or payload.period_start != invoice.period_start
        ):
            event.outcome = "REJECTED"
            event.processed_at = now
            raise AppError(
                ErrorCode.PAYMENT_VERIFICATION_FAILED,
                "The payment callback does not match the invoice",
                422,
            )
        existing = await repository.payment_by_provider_payment(db, invoice.id, payload.payment_id)
        if existing is not None:
            event.outcome = "DUPLICATE"
            event.processed_at = now
            return WebhookResult(status="duplicate")
        if invoice.status == "PAID":
            event.outcome = "DUPLICATE"
            event.processed_at = now
            return WebhookResult(status="duplicate")
        succeeded = payload.type == "payment.succeeded"
        db.add(
            PaymentRecord(
                id=uuid4(),
                invoice_id=invoice.id,
                business_id=invoice.business_id,
                provider=payload.provider,
                provider_payment_id=payload.payment_id,
                event_id=payload.event_id,
                amount=payload.amount,
                currency=payload.currency,
                status="VERIFIED" if succeeded else "REJECTED",
                recorded_at=now,
            )
        )
        if succeeded and invoice.status == "OPEN":
            invoice.status = "PAID"
            invoice.paid_at = now
        try:
            await _transition(
                db,
                invoice.business_id,
                invoice.subscription_id,
                invoice.subscription_version,
                "ACTIVE" if succeeded else "PAST_DUE",
                "Payment verified" if succeeded else "Payment failed",
                period_must_be_current=True,
            )
        except VersionConflictError:
            event.outcome = "IGNORED"
            event.processed_at = now
            return WebhookResult(status="ignored")
        event.outcome = "APPLIED"
        event.processed_at = now
        return WebhookResult(status="applied")
