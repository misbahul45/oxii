from __future__ import annotations

import pytest

from oxii.modules.support.domain import (
    contains_secret,
    find_secrets,
    normalize_idempotency_key,
    normalize_incident_code,
    redact_text,
    request_hash,
    sanitize_attachment_name,
    tracking_number,
)

pytestmark = pytest.mark.unit


class TestSecretDetection:
    def test_detects_password_assignment(self) -> None:
        assert contains_secret("password = hunter2secret")

    def test_detects_api_key_assignment(self) -> None:
        assert contains_secret('api_key: "abcd1234efgh5678"')

    def test_detects_aws_key(self) -> None:
        assert contains_secret("AKIAIOSFODNN7EXAMPLE")

    def test_detects_jwt(self) -> None:
        token = (
            "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0."
            "SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJVadQssw5c"
        )
        assert contains_secret(f"Authorization: Bearer {token}")
        assert contains_secret(token)

    def test_detects_private_key_block(self) -> None:
        assert contains_secret("-----BEGIN PRIVATE KEY-----\nMIIB\n-----END PRIVATE KEY-----")

    def test_detects_github_token(self) -> None:
        assert contains_secret("ghp_abcdefghijklmnopqrstuvwxyz1234567890")

    def test_detects_bearer_token(self) -> None:
        assert contains_secret("bearer abcdef1234567890abcdef")

    def test_clean_text_passes(self) -> None:
        assert not contains_secret("Pesanan saya terlambat dua hari")
        assert not contains_secret("kode insiden INC-2211")

    def test_find_secrets_returns_kinds(self) -> None:
        found = find_secrets("token: abcdef12345678 and AKIAIOSFODNN7EXAMPLE")
        kinds = {kind for kind, _matched in found}
        assert "credential_assignment" in kinds
        assert "aws_access_key" in kinds


class TestRedaction:
    def test_redact_text_replaces_credentials(self) -> None:
        text = "password = hunter2secret untuk login"
        redacted = redact_text(text)
        assert "hunter2secret" not in redacted
        assert "[REDACTED]" in redacted
        assert not contains_secret(redacted)

    def test_redact_text_keeps_clean_text(self) -> None:
        assert redact_text("halo") == "halo"


class TestIncidentCode:
    def test_normalizes(self) -> None:
        assert normalize_incident_code("  INC-2211 ") == "INC-2211"

    @pytest.mark.parametrize("raw", ["", "abc", "has space here", "x" * 65, "-lead"])
    def test_rejects_invalid(self, raw: str) -> None:
        with pytest.raises(ValueError):
            normalize_incident_code(raw)


class TestIdempotencyKey:
    def test_normalizes(self) -> None:
        assert normalize_idempotency_key(" key-1 ") == "key-1"

    @pytest.mark.parametrize("raw", ["", "   ", "x" * 201])
    def test_rejects_invalid(self, raw: str) -> None:
        with pytest.raises(ValueError):
            normalize_idempotency_key(raw)


class TestAttachmentName:
    def test_strips_path(self) -> None:
        assert sanitize_attachment_name("../../etc/passwd") == "passwd"
        assert sanitize_attachment_name("lampiran\\foto.png") == "foto.png"

    def test_rejects_empty(self) -> None:
        with pytest.raises(ValueError):
            sanitize_attachment_name("   ")


class TestTrackingAndHash:
    def test_tracking_number_stable_and_prefixed(self) -> None:
        first = tracking_number("request-1")
        assert first == tracking_number("request-1")
        assert first.startswith("TKT-")
        assert tracking_number("request-2") != first

    def test_request_hash_stable(self) -> None:
        assert request_hash("a", 1) == request_hash("a", 1)
        assert request_hash("a", 1) != request_hash("a", 2)
