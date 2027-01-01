import hashlib
import hmac
import json
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from oxii.core.errors import AppError, ConfigError
from oxii.modules.billing.payments import SIGNATURE_TOLERANCE_SECONDS, verify_webhook_signature
from oxii.modules.billing.schemas import (
    CheckoutRequest,
    LimitCheckRequest,
    WebhookPayload,
)

pytestmark = pytest.mark.unit

SECRET = "unit-webhook-secret-0123456789abcdef"
NOW = datetime(2027, 6, 15, 12, 0, 0, tzinfo=UTC)


def sign(body: bytes, timestamp: int, secret: str = SECRET) -> str:
    digest = hmac.new(secret.encode(), f"{timestamp}.".encode() + body, hashlib.sha256).hexdigest()
    return f"t={timestamp},v1={digest}"


def payload_body(**overrides: object) -> bytes:
    payload = {
        "provider": "sandbox",
        "event_id": f"evt-{uuid4().hex}",
        "type": "payment.succeeded",
        "invoice_id": f"sandbox-{uuid4().hex}",
        "payment_id": f"pay-{uuid4().hex}",
        "amount": "100000",
        "currency": "IDR",
        "period_start": "2027-06-15T00:00:00Z",
        "timestamp": int(NOW.timestamp()),
    }
    payload.update(overrides)
    return json.dumps(payload).encode()


def test_signature_verification_accepts_a_valid_header() -> None:
    body = payload_body()
    timestamp = int(NOW.timestamp())
    assert (
        verify_webhook_signature(
            secret=SECRET, signature=sign(body, timestamp), raw_body=body, now=NOW
        )
        == timestamp
    )


def test_signature_verification_rejects_a_missing_header() -> None:
    with pytest.raises(AppError) as excinfo:
        verify_webhook_signature(secret=SECRET, signature=None, raw_body=b"{}", now=NOW)
    assert excinfo.value.status_code == 401
    assert excinfo.value.code == "INVALID_SIGNATURE"


def test_signature_verification_rejects_a_malformed_header() -> None:
    with pytest.raises(AppError):
        verify_webhook_signature(secret=SECRET, signature="v1=abc", raw_body=b"{}", now=NOW)
    with pytest.raises(AppError):
        verify_webhook_signature(
            secret=SECRET, signature="t=notanumber,v1=abc", raw_body=b"{}", now=NOW
        )


def test_signature_verification_rejects_a_wrong_digest() -> None:
    body = payload_body()
    timestamp = int(NOW.timestamp())
    forged = sign(body, timestamp, secret="another-secret-0123456789abcdef")
    with pytest.raises(AppError) as excinfo:
        verify_webhook_signature(secret=SECRET, signature=forged, raw_body=body, now=NOW)
    assert excinfo.value.code == "INVALID_SIGNATURE"


def test_signature_verification_rejects_a_tampered_body() -> None:
    body = payload_body()
    timestamp = int(NOW.timestamp())
    signature = sign(body, timestamp)
    with pytest.raises(AppError):
        verify_webhook_signature(secret=SECRET, signature=signature, raw_body=body + b" ", now=NOW)


def test_signature_verification_rejects_a_stale_timestamp() -> None:
    body = payload_body()
    stale = int(NOW.timestamp()) - SIGNATURE_TOLERANCE_SECONDS - 1
    with pytest.raises(AppError) as excinfo:
        verify_webhook_signature(secret=SECRET, signature=sign(body, stale), raw_body=body, now=NOW)
    assert excinfo.value.status_code == 401


def test_signature_verification_requires_a_configured_secret() -> None:
    body = payload_body()
    timestamp = int(NOW.timestamp())
    with pytest.raises(ConfigError):
        verify_webhook_signature(secret="", signature=sign(body, timestamp), raw_body=body, now=NOW)


def test_webhook_payload_validation() -> None:
    payload = WebhookPayload.model_validate_json(payload_body())
    assert payload.type == "payment.succeeded"
    assert payload.currency == "IDR"
    with pytest.raises(ValidationError):
        WebhookPayload.model_validate_json(payload_body(amount="12.5"))
    with pytest.raises(ValidationError):
        WebhookPayload.model_validate_json(payload_body(currency="USD"))
    with pytest.raises(ValidationError):
        WebhookPayload.model_validate_json(payload_body(type="payment.unknown"))
    with pytest.raises(ValidationError):
        WebhookPayload.model_validate_json(payload_body(event_id=""))


def test_checkout_request_requires_a_subscription_id() -> None:
    request = CheckoutRequest(subscription_id=uuid4())
    assert request.subscription_id is not None
    with pytest.raises(ValidationError):
        CheckoutRequest.model_validate({})
    with pytest.raises(ValidationError):
        CheckoutRequest.model_validate({"subscription_id": "not-a-uuid"})


def test_limit_check_request_bounds_quantity() -> None:
    assert LimitCheckRequest().quantity == 1
    with pytest.raises(ValidationError):
        LimitCheckRequest(quantity=0)
    with pytest.raises(ValidationError):
        LimitCheckRequest(quantity=1_000_000_001)
    with pytest.raises(ValidationError):
        LimitCheckRequest(metric_code="OTHER")
