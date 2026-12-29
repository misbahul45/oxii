from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from oxii.core.errors import ForbiddenError


@dataclass(frozen=True, slots=True)
class PreferenceEvidence:
    tenant_id: UUID
    owner_id: UUID
    document_version_id: UUID
    published_at: datetime
    content_digest: bytes
    supported_value: str
    available: bool


@dataclass(frozen=True, slots=True)
class ConfirmedPreference:
    preference: str
    evidence: PreferenceEvidence


def confirm_preference(
    tenant_id: UUID,
    owner_id: UUID,
    preference: str,
    evidence: PreferenceEvidence | None,
    *,
    confirmed: bool,
) -> ConfirmedPreference:
    if evidence is None:
        raise ValueError("Preference evidence required")
    if evidence.tenant_id != tenant_id or evidence.owner_id != owner_id:
        raise ForbiddenError("Preference access denied")
    if (
        not confirmed
        or not evidence.available
        or evidence.published_at.utcoffset() is None
        or len(evidence.content_digest) != 32
        or not preference.strip()
        or preference != evidence.supported_value
    ):
        raise ValueError("Explicit confirmation and current supporting evidence required")
    return ConfirmedPreference(preference, evidence)
