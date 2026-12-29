from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx
import pytest

from oxii.core.config import AppEnv, Settings
from oxii.infrastructure import auth_mail

RECIPIENT = "owner@resend.dev"
OTHER_DEV_MAILBOX = "other@resend.dev"
FOREIGN_RECIPIENT = "someone@example.com"
TOKEN = "tok-url-safe_123"
DELIVERY_ID = "delivery-1"
SANDBOX_SENDER = "OXII <onboarding@resend.dev>"


def _config(
    environment: AppEnv,
    base_url: str,
    from_email: str = SANDBOX_SENDER,
    dev_recipient: str = RECIPIENT,
) -> auth_mail.ResendMailConfig:
    return auth_mail.ResendMailConfig(
        api_key="re_test_key_123",
        from_email=from_email,
        base_url=base_url,
        environment=environment,
        dev_recipient=dev_recipient,
    )


def _recording_transport(
    status_code: int = 200,
    body: dict[str, Any] | None = None,
) -> tuple[list[httpx.Request], httpx.MockTransport]:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(status_code, json=body if body is not None else {"id": "email-1"})

    return requests, httpx.MockTransport(handler)


def _failing_transport() -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    return httpx.MockTransport(handler)


def _wire_mail(monkeypatch: pytest.MonkeyPatch, transport: httpx.MockTransport) -> None:
    monkeypatch.setattr(
        auth_mail,
        "_load_config",
        lambda: _config(AppEnv.DEVELOPMENT, "http://localhost:3000"),
    )
    monkeypatch.setattr(auth_mail, "_TRANSPORT", transport)


async def test_verify_email_posts_branded_resend_payload(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    requests, transport = _recording_transport()
    _wire_mail(monkeypatch, transport)

    await auth_mail.send_auth_email(
        recipient=RECIPIENT, purpose="verify", token=TOKEN, delivery_id=DELIVERY_ID
    )

    assert len(requests) == 1
    request = requests[0]
    assert request.method == "POST"
    assert str(request.url) == "https://api.resend.com/emails"
    assert request.headers["authorization"] == "Bearer re_test_key_123"
    assert request.headers["idempotency-key"] == DELIVERY_ID
    payload = json.loads(request.content)
    assert payload["from"] == "OXII <onboarding@resend.dev>"
    assert payload["to"] == [RECIPIENT]
    assert payload["subject"] == "Verifikasi email OXII Anda"
    link = f"http://localhost:3000/auth/email/verify#token={TOKEN}"
    assert link in payload["text"]
    assert link in payload["html"]


async def test_reset_email_posts_password_reset_link(monkeypatch: pytest.MonkeyPatch) -> None:
    requests, transport = _recording_transport()
    _wire_mail(monkeypatch, transport)

    await auth_mail.send_auth_email(
        recipient=RECIPIENT, purpose="reset", token=TOKEN, delivery_id=DELIVERY_ID
    )

    assert len(requests) == 1
    payload = json.loads(requests[0].content)
    assert payload["subject"] == "Atur ulang kata sandi OXII Anda"
    link = f"http://localhost:3000/auth/password/reset#token={TOKEN}"
    assert link in payload["text"]
    assert link in payload["html"]
    assert "/auth/email/verify" not in payload["text"]


async def test_idempotency_key_follows_delivery_id_per_call(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    requests, transport = _recording_transport()
    _wire_mail(monkeypatch, transport)

    await auth_mail.send_auth_email(
        recipient=RECIPIENT, purpose="verify", token=TOKEN, delivery_id="delivery-2"
    )

    assert requests[0].headers["idempotency-key"] == "delivery-2"


async def test_html_escapes_token_in_fragment(monkeypatch: pytest.MonkeyPatch) -> None:
    requests, transport = _recording_transport()
    _wire_mail(monkeypatch, transport)
    hostile_token = '"><script>alert(1)</script>'

    await auth_mail.send_auth_email(
        recipient=RECIPIENT, purpose="verify", token=hostile_token, delivery_id=DELIVERY_ID
    )

    payload = json.loads(requests[0].content)
    assert "<script>" not in payload["html"]


async def test_development_rejects_non_sandbox_recipient(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    requests, transport = _recording_transport()
    _wire_mail(monkeypatch, transport)

    with pytest.raises(RuntimeError, match="resend\\.dev"):
        await auth_mail.send_auth_email(
            recipient=FOREIGN_RECIPIENT, purpose="verify", token=TOKEN, delivery_id=DELIVERY_ID
        )

    assert requests == []


async def test_development_rejects_other_resend_dev_mailbox(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    requests, transport = _recording_transport()
    _wire_mail(monkeypatch, transport)

    with pytest.raises(RuntimeError, match="resend\\.dev"):
        await auth_mail.send_auth_email(
            recipient=OTHER_DEV_MAILBOX, purpose="verify", token=TOKEN, delivery_id=DELIVERY_ID
        )

    assert requests == []


async def test_dev_mailbox_setting_must_be_resend_dev_address() -> None:
    with pytest.raises(ValueError, match="resend\\.dev"):
        Settings(
            _env_file=None,
            resend_dev_recipient="owner@example.com",
        )


async def test_production_rejects_sandbox_sender(monkeypatch: pytest.MonkeyPatch) -> None:
    requests, transport = _recording_transport()
    monkeypatch.setattr(
        auth_mail,
        "_load_config",
        lambda: _config(AppEnv.PRODUCTION, "https://oxii.example.com", from_email=SANDBOX_SENDER),
    )
    monkeypatch.setattr(auth_mail, "_TRANSPORT", transport)

    with pytest.raises(RuntimeError, match="resend\\.dev"):
        await auth_mail.send_auth_email(
            recipient=FOREIGN_RECIPIENT, purpose="verify", token=TOKEN, delivery_id=DELIVERY_ID
        )

    assert requests == []


async def test_missing_api_key_raises_without_transport(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("RESEND_API_KEY", raising=False)
    monkeypatch.delenv("RESEND_FROM_EMAIL", raising=False)
    monkeypatch.setattr(
        auth_mail,
        "get_settings",
        lambda: Settings(
            _env_file=None,
            app_env=AppEnv.DEVELOPMENT,
            web_base_url="http://localhost:3000",
        ),
    )
    monkeypatch.setattr(auth_mail, "_TRANSPORT", httpx.MockTransport(_unused_handler))

    with pytest.raises(RuntimeError, match="not configured"):
        await auth_mail.send_auth_email(
            recipient=RECIPIENT, purpose="verify", token=TOKEN, delivery_id=DELIVERY_ID
        )


async def test_env_file_key_is_loaded_through_settings(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("RESEND_API_KEY=re_env_file_key\nRESEND_DEV_RECIPIENT=owner@resend.dev\n")
    monkeypatch.delenv("RESEND_API_KEY", raising=False)
    monkeypatch.delenv("RESEND_FROM_EMAIL", raising=False)
    monkeypatch.setattr(
        auth_mail,
        "get_settings",
        lambda: Settings(_env_file=env_file, web_base_url="http://localhost:3000"),
    )
    requests, transport = _recording_transport()
    monkeypatch.setattr(auth_mail, "_TRANSPORT", transport)

    await auth_mail.send_auth_email(
        recipient=RECIPIENT, purpose="verify", token=TOKEN, delivery_id=DELIVERY_ID
    )

    assert requests[0].headers["authorization"] == "Bearer re_env_file_key"


@pytest.mark.parametrize("environment", [AppEnv.PREVIEW, AppEnv.PRODUCTION])
async def test_production_rejects_sandbox_recipient(
    monkeypatch: pytest.MonkeyPatch, environment: AppEnv
) -> None:
    requests, transport = _recording_transport()
    monkeypatch.setattr(
        auth_mail,
        "_load_config",
        lambda: _config(environment, "https://oxii.example.com"),
    )
    monkeypatch.setattr(auth_mail, "_TRANSPORT", transport)

    with pytest.raises(RuntimeError, match="resend\\.dev"):
        await auth_mail.send_auth_email(
            recipient=RECIPIENT, purpose="verify", token=TOKEN, delivery_id=DELIVERY_ID
        )

    assert requests == []


@pytest.mark.parametrize("environment", [AppEnv.PREVIEW, AppEnv.PRODUCTION])
async def test_production_requires_https_public_origin(
    monkeypatch: pytest.MonkeyPatch, environment: AppEnv
) -> None:
    requests, transport = _recording_transport()
    monkeypatch.setattr(
        auth_mail,
        "_load_config",
        lambda: _config(
            environment,
            "http://oxii.example.com",
            from_email="OXII <noreply@oxii.example.com>",
        ),
    )
    monkeypatch.setattr(auth_mail, "_TRANSPORT", transport)

    with pytest.raises(RuntimeError, match="HTTPS"):
        await auth_mail.send_auth_email(
            recipient=FOREIGN_RECIPIENT, purpose="verify", token=TOKEN, delivery_id=DELIVERY_ID
        )

    assert requests == []


async def _unused_handler(request: httpx.Request) -> httpx.Response:
    raise AssertionError("no HTTP request expected")


async def test_http_error_response_raises_sanitized_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    leaky_body = {"message": f"rejected {TOKEN}", "name": "validation_error"}
    requests, transport = _recording_transport(status_code=422, body=leaky_body)
    _wire_mail(monkeypatch, transport)

    with pytest.raises(RuntimeError) as excinfo:
        await auth_mail.send_auth_email(
            recipient=RECIPIENT, purpose="verify", token=TOKEN, delivery_id=DELIVERY_ID
        )

    assert "422" in str(excinfo.value)
    assert TOKEN not in str(excinfo.value)
    assert "rejected" not in str(excinfo.value)
    assert requests[0].headers["idempotency-key"] == DELIVERY_ID


async def test_transport_failure_raises_sanitized_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _wire_mail(monkeypatch, _failing_transport())

    with pytest.raises(RuntimeError) as excinfo:
        await auth_mail.send_auth_email(
            recipient=RECIPIENT, purpose="reset", token=TOKEN, delivery_id=DELIVERY_ID
        )

    assert TOKEN not in str(excinfo.value)
    assert "connection refused" not in str(excinfo.value)


async def test_empty_delivery_id_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    requests, transport = _recording_transport()
    _wire_mail(monkeypatch, transport)

    with pytest.raises(RuntimeError):
        await auth_mail.send_auth_email(
            recipient=RECIPIENT, purpose="verify", token=TOKEN, delivery_id=""
        )

    assert requests == []
