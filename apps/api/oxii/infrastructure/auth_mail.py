"""Resend-backed authentication email delivery with environment sandboxing."""

from __future__ import annotations

from dataclasses import dataclass
from html import escape
from typing import Literal
from urllib.parse import quote

import httpx

from oxii.core.config import AppEnv, get_settings

_RESEND_API_URL = "https://api.resend.com/emails"
_RESEND_SANDBOX_DOMAIN = "@resend.dev"
_RESEND_SANDBOX_SENDER = "OXII <onboarding@resend.dev>"
_RESEND_SANDBOX_SENDER_ADDRESS = "onboarding@resend.dev"
_REQUEST_TIMEOUT_SECONDS = 10.0

_TRANSPORT: httpx.AsyncBaseTransport | None = None

_PURPOSE_PATHS: dict[str, str] = {
    "verify": "/auth/email/verify",
    "reset": "/auth/password/reset",
}
_PURPOSE_SUBJECTS: dict[str, str] = {
    "verify": "Verifikasi email OXII Anda",
    "reset": "Atur ulang kata sandi OXII Anda",
}


@dataclass(frozen=True)
class ResendMailConfig:
    api_key: str
    from_email: str
    base_url: str
    environment: AppEnv
    dev_recipient: str = "delivered@resend.dev"


def _load_config() -> ResendMailConfig:
    settings = get_settings()
    api_key = settings.resend_api_key.get_secret_value().strip()
    from_email = settings.resend_from_email.strip()
    base_url = settings.web_base_url.strip().rstrip("/")
    if not api_key or not base_url:
        raise RuntimeError("Email delivery is not configured")
    if settings.is_production_like and not from_email:
        raise RuntimeError("Email delivery is not configured")
    return ResendMailConfig(
        api_key=api_key,
        from_email=from_email or _RESEND_SANDBOX_SENDER,
        base_url=base_url,
        environment=settings.app_env,
        dev_recipient=settings.resend_dev_recipient,
    )


def _validate(config: ResendMailConfig, recipient: str) -> None:
    sandboxed = recipient.lower().endswith(_RESEND_SANDBOX_DOMAIN)
    if config.environment in {AppEnv.DEVELOPMENT, AppEnv.TEST}:
        if recipient.lower() != config.dev_recipient:
            raise RuntimeError(
                "Email delivery in this environment is restricted to a single "
                "resend.dev test recipient"
            )
        return
    if sandboxed or _RESEND_SANDBOX_SENDER_ADDRESS in config.from_email.lower():
        raise RuntimeError("resend.dev sandbox addresses are not allowed in this environment")
    if not config.base_url.startswith("https://"):
        raise RuntimeError("The public email origin must use HTTPS in this environment")


def _build_link(config: ResendMailConfig, purpose: str, token: str) -> str:
    return f"{config.base_url}{_PURPOSE_PATHS[purpose]}#token={quote(token, safe='')}"


def _build_text(purpose: str, link: str) -> str:
    if purpose == "verify":
        intro = (
            "Terima kasih telah mendaftar di OXII. Buka tautan berikut untuk "
            "memverifikasi alamat email Anda:"
        )
        footer = "Jika Anda tidak merasa mendaftar, abaikan email ini."
    else:
        intro = (
            "Kami menerima permintaan pengaturan ulang kata sandi akun OXII Anda. "
            "Buka tautan berikut untuk membuat kata sandi baru:"
        )
        footer = (
            "Jika Anda tidak meminta pengaturan ulang, abaikan email ini. "
            "Kata sandi Anda tidak berubah."
        )
    return (
        f"{intro}\n\n{link}\n\nTautan ini sekali pakai dan memiliki batas waktu.\n\n"
        f"{footer}\n\nTim OXII"
    )


def _build_html(purpose: str, link: str) -> str:
    escaped_link = escape(link, quote=True)
    if purpose == "verify":
        heading = "Verifikasi email Anda"
        body = (
            "Terima kasih telah mendaftar di OXII. Buka tautan berikut untuk "
            "memverifikasi alamat email Anda."
        )
        action = "Verifikasi email"
        footer = "Jika Anda tidak merasa mendaftar, abaikan email ini."
    else:
        heading = "Atur ulang kata sandi Anda"
        body = "Kami menerima permintaan pengaturan ulang kata sandi akun OXII Anda."
        action = "Atur ulang kata sandi"
        footer = (
            "Jika Anda tidak meminta pengaturan ulang, abaikan email ini. "
            "Kata sandi Anda tidak berubah."
        )
    return (
        '<div style="font-family:Arial,Helvetica,sans-serif;color:#1f2937;'
        'max-width:480px;margin:0 auto">'
        f'<h2 style="color:#111827">{heading}</h2>'
        f"<p>{body}</p>"
        f'<p><a href="{escaped_link}" style="background-color:#4f46e5;color:#ffffff;'
        f'padding:10px 18px;border-radius:6px;text-decoration:none;display:inline-block">'
        f"{action}</a></p>"
        f"<p>Atau salin tautan berikut ke peramban Anda:<br>{escaped_link}</p>"
        '<p style="font-size:12px;color:#6b7280">'
        "Tautan ini sekali pakai dan memiliki batas waktu.</p>"
        f'<p style="font-size:12px;color:#6b7280">{footer}</p>'
        '<p style="font-size:12px;color:#6b7280">Tim OXII</p>'
        "</div>"
    )


async def send_auth_email(
    *,
    recipient: str,
    purpose: Literal["verify", "reset"],
    token: str,
    delivery_id: str,
) -> None:
    if purpose not in _PURPOSE_PATHS:
        raise RuntimeError("Unsupported authentication email purpose")
    if not token or not delivery_id:
        raise RuntimeError("Authentication email requires a token and a delivery identifier")
    normalized_recipient = recipient.strip()
    config = _load_config()
    _validate(config, normalized_recipient)
    link = _build_link(config, purpose, token)
    payload = {
        "from": config.from_email,
        "to": [normalized_recipient],
        "subject": _PURPOSE_SUBJECTS[purpose],
        "text": _build_text(purpose, link),
        "html": _build_html(purpose, link),
    }
    headers = {
        "authorization": f"Bearer {config.api_key}",
        "idempotency-key": delivery_id,
    }
    try:
        async with httpx.AsyncClient(
            transport=_TRANSPORT, timeout=_REQUEST_TIMEOUT_SECONDS
        ) as client:
            response = await client.post(_RESEND_API_URL, json=payload, headers=headers)
    except httpx.HTTPError:
        raise RuntimeError("Email delivery failed") from None
    if response.status_code // 100 != 2:
        raise RuntimeError(f"Email delivery failed with status {response.status_code}")
