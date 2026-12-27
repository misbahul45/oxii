"""QStash request signature verification through the official Receiver SDK."""

from __future__ import annotations

from qstash.errors import SignatureError
from qstash.receiver import Receiver

from oxii.core.config import Settings
from oxii.core.errors import AppError, ErrorCode


def verify_qstash_signature(
    *,
    settings: Settings,
    signature: str | None,
    raw_body: bytes,
    url: str | None = None,
) -> None:
    if not signature:
        raise AppError(ErrorCode.INVALID_SIGNATURE, "Missing Upstash-Signature header", 401)
    current_key = settings.qstash_current_signing_key.get_secret_value()
    next_key = settings.qstash_next_signing_key.get_secret_value()
    if not current_key or not next_key:
        raise AppError(
            ErrorCode.CONFIGURATION_ERROR,
            "QStash signing keys are not configured",
            503,
        )
    body_text = raw_body.decode("utf-8")
    try:
        Receiver(current_key, next_key).verify(
            signature=signature,
            body=body_text,
            url=url if url is not None else settings.qstash_callback_url,
        )
    except SignatureError as exc:
        raise AppError(
            ErrorCode.INVALID_SIGNATURE, "Invalid QStash signature", 401
        ) from exc
