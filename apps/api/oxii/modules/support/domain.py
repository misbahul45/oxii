from __future__ import annotations

import hashlib
import re
from enum import StrEnum

SUPPORT_OPEN_EVENT = "support.open.v1"
SUPPORT_TICKET_REDACTED_EVENT = "support.ticket_redacted.v1"
TICKET_REPLY_EVENT = "tickets.verified.v1"
ACCESS_REQUESTED_EVENT = "support.access_requested.v1"

OPEN_OPERATION = "support.open"
REDACT_OPERATION = "support.redact"
REPLY_OPERATION = "support.reply"
ACCESS_REQUEST_OPERATION = "support.access_request"

TICKET_STATUS_NEW = "new"
TICKET_STATUS_OPEN = "open"
TICKET_STATUS_CLOSED = "closed"

INCIDENT_CODE_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]{3,63}$")
MAX_IDEMPOTENCY_KEY_LENGTH = 200
MAX_REASON_LENGTH = 500
MAX_SUBJECT_LENGTH = 200
MAX_DESCRIPTION_LENGTH = 5000
MAX_ATTACHMENTS = 5
MAX_ATTACHMENT_NAME_LENGTH = 120
MAX_ATTACHMENT_CONTENT_LENGTH = 20000
MAX_MESSAGE_LENGTH = 5000


class SupportCategory(StrEnum):
    ACCOUNT = "account"
    BILLING = "billing"
    BUG = "bug"
    DATA = "data"
    OTHER = "other"


_SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("private_key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("github_token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
    (
        "github_fine_grained_token",
        re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
    ),
    ("slack_token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("stripe_live_key", re.compile(r"\b[sr]k_live_[0-9A-Za-z]{16,}\b")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{5,}\b")),
    ("bearer_token", re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]{10,}")),
    (
        "credential_assignment",
        re.compile(
            r"(?i)\b(?:api[_-]?key|api[_-]?secret|secret|password|passwd|pwd|token|"
            r"access[_-]?token|auth[_-]?token|client[_-]?secret|authorization)"
            r"\s*[:=]\s*[\"']?[A-Za-z0-9/+_.~=-]{8,}[\"']?"
        ),
    ),
)


def find_secrets(text: str) -> list[tuple[str, str]]:
    """Return (kind, matched_text) pairs for anything that looks like a credential."""
    found: list[tuple[str, str]] = []
    for kind, pattern in _SECRET_PATTERNS:
        for match in pattern.finditer(text):
            found.append((kind, match.group(0)))
    found.sort(key=lambda item: len(item[1]), reverse=True)
    return found


def contains_secret(text: str) -> bool:
    return any(pattern.search(text) is not None for _kind, pattern in _SECRET_PATTERNS)


REDACTION_PLACEHOLDER = "[REDACTED]"


def redact_text(text: str) -> str:
    """Replace every credential-looking span with a fixed placeholder."""
    redacted = text
    for _kind, pattern in _SECRET_PATTERNS:
        redacted = pattern.sub(REDACTION_PLACEHOLDER, redacted)
    return redacted


def normalize_incident_code(raw: str) -> str:
    code = raw.strip()
    if not INCIDENT_CODE_PATTERN.match(code):
        raise ValueError(
            "incident_code must be 4-64 characters of letters, digits and dashes, "
            "starting with a letter or digit"
        )
    return code


def tracking_number(request_id: object) -> str:
    digest = hashlib.sha256(str(request_id).encode("utf-8")).hexdigest()[:12].upper()
    return f"TKT-{digest}"


def request_hash(*parts: object) -> str:
    payload = "\x1f".join(str(part) for part in parts)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def normalize_idempotency_key(raw: str) -> str:
    key = raw.strip()
    if not key or len(key) > MAX_IDEMPOTENCY_KEY_LENGTH:
        raise ValueError(
            "Idempotency-Key must be a non-empty value of at most "
            f"{MAX_IDEMPOTENCY_KEY_LENGTH} characters"
        )
    return key


def sanitize_attachment_name(raw: str) -> str:
    name = raw.strip().replace("\\", "/").split("/")[-1]
    if not name or len(name) > MAX_ATTACHMENT_NAME_LENGTH:
        raise ValueError("Attachment name must be 1-120 characters without path separators")
    return name
