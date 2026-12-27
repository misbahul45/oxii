"""Pure job state-machine and retry policies independent of HTTP or storage."""

from __future__ import annotations

from datetime import datetime

from oxii.modules.jobs.types import JobStatus

ALLOWED_TRANSITIONS: dict[JobStatus, frozenset[JobStatus]] = {
    JobStatus.QUEUED: frozenset(
        {JobStatus.DISPATCHING, JobStatus.RUNNING, JobStatus.CANCELLED}
    ),
    JobStatus.DISPATCHING: frozenset(
        {
            JobStatus.RUNNING,
            JobStatus.DISPATCH_FAILED,
            JobStatus.FAILED,
            JobStatus.CANCELLED,
        }
    ),
    JobStatus.RUNNING: frozenset(
        {
            JobStatus.COMPLETED,
            JobStatus.FAILED,
            JobStatus.RETRYING,
            JobStatus.AWAITING_APPROVAL,
            JobStatus.CANCELLED,
        }
    ),
    JobStatus.AWAITING_APPROVAL: frozenset(
        {JobStatus.RUNNING, JobStatus.FAILED, JobStatus.CANCELLED}
    ),
    JobStatus.RETRYING: frozenset(
        {JobStatus.DISPATCHING, JobStatus.RUNNING, JobStatus.FAILED, JobStatus.CANCELLED}
    ),
    JobStatus.DISPATCH_FAILED: frozenset(
        {JobStatus.DISPATCHING, JobStatus.CANCELLED, JobStatus.FAILED}
    ),
    JobStatus.COMPLETED: frozenset(),
    JobStatus.FAILED: frozenset(),
    JobStatus.CANCELLED: frozenset(),
}

TERMINAL_STATUSES: frozenset[JobStatus] = frozenset(
    {JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED}
)

CLAIMABLE_STATUSES: frozenset[JobStatus] = frozenset(
    {JobStatus.QUEUED, JobStatus.DISPATCHING, JobStatus.RETRYING}
)


class InvalidJobTransition(Exception):
    def __init__(self, current: JobStatus, target: JobStatus) -> None:
        super().__init__(f"Invalid job transition: {current.value} -> {target.value}")
        self.current = current
        self.target = target


def can_transition(current: JobStatus | str, target: JobStatus | str) -> bool:
    source = JobStatus(current)
    destination = JobStatus(target)
    return destination in ALLOWED_TRANSITIONS[source]


def assert_transition(current: JobStatus | str, target: JobStatus | str) -> None:
    if not can_transition(current, target):
        raise InvalidJobTransition(JobStatus(current), JobStatus(target))


def is_terminal(status: JobStatus | str) -> bool:
    return JobStatus(status) in TERMINAL_STATUSES


def can_access_job(*, role: str, user_id: object, job_user_id: object) -> bool:
    return role == "admin" or user_id == job_user_id


def failure_transition(attempt_count: int, max_attempts: int) -> JobStatus:
    """Return RETRYING when another attempt is allowed, otherwise FAILED."""
    if attempt_count < max_attempts:
        return JobStatus.RETRYING
    return JobStatus.FAILED


def can_claim(
    *,
    status: JobStatus | str,
    attempt_count: int,
    max_attempts: int,
    lease_expires_at: datetime | None,
    now: datetime,
) -> bool:
    if attempt_count >= max_attempts:
        return False
    current = JobStatus(status)
    if current in CLAIMABLE_STATUSES:
        return True
    if current is JobStatus.RUNNING:
        return lease_expires_at is not None and lease_expires_at <= now
    return False
