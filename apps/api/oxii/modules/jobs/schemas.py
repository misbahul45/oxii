from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from oxii.modules.jobs.types import JobStatus


class JobCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task: str = Field(min_length=1, max_length=20000)

    @field_validator("task")
    @classmethod
    def _strip_task(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("task must not be blank")
        return stripped


class JobErrorInfo(BaseModel):
    code: str
    message: str


class JobCheckpointInfo(BaseModel):
    thread_id: str
    graph_version: str
    run_id: uuid.UUID | None = None
    status: str | None = None


class JobTimingInfo(BaseModel):
    duration_ms: int | None = None
    attempt_count: int
    max_attempts: int


class JobDetail(BaseModel):
    job_id: uuid.UUID
    task: str
    job_type: str
    status: JobStatus
    attempt_count: int
    max_attempts: int
    created_at: datetime
    updated_at: datetime
    started_at: datetime | None = None
    completed_at: datetime | None = None
    result: dict[str, Any] | None = None
    error: JobErrorInfo | None = None
    checkpoint: JobCheckpointInfo | None = None
    timing: JobTimingInfo | None = None


class JobAcceptedData(BaseModel):
    job_id: uuid.UUID
    status: JobStatus


class JobAcceptedResponse(BaseModel):
    data: JobAcceptedData
    request_id: str


class JobListData(BaseModel):
    items: list[JobDetail]
    page: int
    page_size: int
    total: int


class JobListResponse(BaseModel):
    data: JobListData
    request_id: str


class JobDetailResponse(BaseModel):
    data: JobDetail
    request_id: str


class JobEventItem(BaseModel):
    event_id: uuid.UUID
    job_id: uuid.UUID
    event_type: str
    workflow_node: str | None = None
    message: str | None = None
    payload: dict[str, Any] | None = None
    created_at: datetime


class JobEventsData(BaseModel):
    items: list[JobEventItem]


class JobEventsResponse(BaseModel):
    data: JobEventsData
    request_id: str


class JobSummaryData(BaseModel):
    total: int
    by_status: dict[str, int]
    active: int
    completed: int
    failed: int


class JobSummaryResponse(BaseModel):
    data: JobSummaryData
    request_id: str


class InternalExecuteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    job_id: uuid.UUID
    dispatch_id: uuid.UUID


class InternalExecuteData(BaseModel):
    job_id: uuid.UUID
    status: JobStatus
    execution: str


class InternalExecuteResponse(BaseModel):
    data: InternalExecuteData
    request_id: str


class RecoverDispatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    limit: int = Field(default=20, ge=1, le=100)


class RecoverDispatchData(BaseModel):
    outbox_recovered: int
    outbox_failed: int
    leases_recovered: int
    leases_failed: int


class RecoverDispatchResponse(BaseModel):
    data: RecoverDispatchData
    request_id: str
