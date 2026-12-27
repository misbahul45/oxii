from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

from pydantic import BaseModel, Field


class ReasoningOutput(BaseModel):
    summary: str = Field(min_length=1)
    key_points: list[str] = Field(default_factory=list)
    recommended_actions: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)
    provider: str
    model: str
    is_mock: bool
    disclaimer: str | None = None


class LLMStructuredOutput(BaseModel):
    """Schema requested from a real LLM; provider metadata is added by OXII."""

    summary: str = Field(min_length=1)
    key_points: list[str] = Field(default_factory=list)
    recommended_actions: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)


@dataclass(frozen=True, slots=True)
class ReasoningRequest:
    task: str
    intent: str
    selected_agent: str
    business_context: dict[str, Any] = field(default_factory=dict)
    iteration: int = 1


class ProviderError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class ReasoningProvider(Protocol):
    @property
    def name(self) -> str: ...

    @property
    def model(self) -> str: ...

    @property
    def is_mock(self) -> bool: ...

    async def generate_structured(self, request: ReasoningRequest) -> ReasoningOutput: ...
