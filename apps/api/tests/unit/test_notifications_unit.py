from __future__ import annotations

import pytest

from oxii.core.errors import AppError
from oxii.modules.notification_governance.domain import (
    compute_request_hash,
    is_authorized_notification_role,
    is_safe_action_url,
    normalize_category,
    normalize_channel,
    normalize_idempotency_key,
    normalize_status_filter,
    reject_nul_bytes,
    should_deliver_notification,
)


@pytest.mark.parametrize(
    ("category", "expected"),
    [
        ("approval_requests", "approval_requests"),
        (" POLICY_CHANGES ", "policy_changes"),
        ("security_alerts", "security_alerts"),
        ("system_updates", "system_updates"),
    ],
)
def test_normalize_category_accepts_known(category: str, expected: str) -> None:
    assert normalize_category(category) == expected


@pytest.mark.parametrize("category", ["", "unknown", "marketing", "billing_sms", "bad\x00cat"])
def test_normalize_category_rejects_unknown(category: str) -> None:
    with pytest.raises(AppError) as exc_info:
        normalize_category(category)
    assert exc_info.value.status_code == 422


@pytest.mark.parametrize("channel", ["in_app", "email", " EMAIL "])
def test_normalize_channel_accepts_available(channel: str) -> None:
    assert normalize_channel(channel) in {"in_app", "email"}


@pytest.mark.parametrize("channel", ["", "sms", "push", "whatsapp", "slack", "in\x00app"])
def test_normalize_channel_rejects_unavailable(channel: str) -> None:
    with pytest.raises(AppError) as exc_info:
        normalize_channel(channel)
    assert exc_info.value.status_code == 422


@pytest.mark.parametrize(
    ("url", "safe"),
    [
        (None, False),
        ("", False),
        ("/automation-policy", True),
        ("/notifications/preferences", True),
        ("//evil.example/path", False),
        ("/\t/evil.example", False),
        ("/\n/evil.example", False),
        ("/\r/evil.example", False),
        ("https://evil.example", False),
        ("javascript:alert(1)", False),
        ("/ok\\..\\bad", False),
    ],
)
def test_is_safe_action_url_blocks_xss_control_chars_and_redirects(
    url: str | None, safe: bool
) -> None:
    assert is_safe_action_url(url) is safe


@pytest.mark.parametrize(
    ("role", "expected"),
    [
        ("owner", True),
        ("admin", False),
        ("user", True),
        ("USER", True),
        ("ADMIN", False),
        ("Admin", False),
        ("member", False),
        ("", False),
    ],
)
def test_is_authorized_notification_role_is_case_sensitive(role: str, expected: bool) -> None:
    assert is_authorized_notification_role(role) is expected


def test_should_deliver_notification_respects_user_preferences() -> None:
    prefs = {
        ("approval_requests", "in_app"): True,
        ("approval_requests", "email"): False,
        ("security_alerts", "in_app"): True,
    }
    assert (
        should_deliver_notification(prefs, category="approval_requests", channel="in_app") is True
    )
    assert (
        should_deliver_notification(prefs, category="approval_requests", channel="email") is False
    )
    assert should_deliver_notification(prefs, category="system_updates", channel="in_app") is True
    assert should_deliver_notification(prefs, category="unknown", channel="in_app") is False
    assert should_deliver_notification(prefs, category="security_alerts", channel="sms") is False


def test_status_filter_idempotency_nul_and_hash() -> None:
    assert normalize_status_filter(None) is None
    assert normalize_status_filter("all") is None
    assert normalize_status_filter("unread") == "unread"
    assert normalize_status_filter("read") == "read"
    with pytest.raises(AppError):
        normalize_status_filter("archived")
    with pytest.raises(AppError):
        reject_nul_bytes("a\x00b", "field")

    assert normalize_idempotency_key("  key-1  ") == "key-1"
    with pytest.raises(AppError):
        normalize_idempotency_key("  ")
    with pytest.raises(AppError):
        normalize_idempotency_key("bad\x00key")

    assert compute_request_hash("a", 1) == compute_request_hash("a", 1)
    assert compute_request_hash("a", 1) != compute_request_hash("a", 2)
