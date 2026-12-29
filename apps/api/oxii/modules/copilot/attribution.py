from collections.abc import Iterable
from dataclasses import dataclass, field
from uuid import UUID

from oxii.core.errors import ForbiddenError


@dataclass(frozen=True, slots=True)
class Fact:
    tenant_id: UUID
    document_version_id: UUID
    subject: str
    value: str
    accessible: bool


@dataclass(frozen=True, slots=True)
class AttributedAnswer:
    value: str
    sources: tuple[UUID, ...]
    limit: str = field(default="supplied_sources_only", init=False)


def attribute_answer(tenant_id: UUID, subject: str, facts: Iterable[Fact]) -> AttributedAnswer:
    sources: dict[UUID, None] = {}
    value = None
    for fact in facts:
        if not fact.accessible or fact.tenant_id != tenant_id:
            raise ForbiddenError("Evidence access denied")
        if fact.subject != subject or not subject.strip() or not fact.value.strip():
            raise ValueError("Relevant evidence required")
        if value is not None and fact.value != value:
            raise ValueError("Conflicting evidence requires clarification")
        sources[fact.document_version_id] = None
        value = fact.value
    if value is None:
        raise ValueError("No evidence available")
    return AttributedAnswer(value, tuple(sources))
