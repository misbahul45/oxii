import json
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from oxii.modules.workspace.operations import Data


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    conversation_id: UUID
    revision_of: UUID | None = None
    question: str = Field(min_length=1, max_length=2000)


def encode_event(event: Data) -> str:
    data = json.dumps(
        event, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":")
    )
    return f"id: {event['seq']}\ndata: {data}\n\n"


class ConversationEdit(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    conversation_id: UUID
    title: str = Field(min_length=1, max_length=100)
    archived: bool


class Rating(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    rating: Literal["up", "down"]
    reason: str = Field(default="", max_length=100)
    comment: str = Field(default="", max_length=1000)


class FeedbackEdit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    run_id: UUID
    feedback: Rating | None


class ApprovalEdit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    run_id: UUID
    approve_action: UUID
