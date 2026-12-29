from dataclasses import dataclass, replace
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True, slots=True)
class Step:
    step_id: UUID
    status: str
    attempts: int
    max_attempts: int
    lease_until: datetime | None


def retry_step(
    steps: tuple[Step, ...], step_id: UUID, *, expected_attempt: int, now: datetime
) -> tuple[Step, ...]:
    matching = [step for step in steps if step.step_id == step_id]
    if len(matching) != 1:
        raise ValueError("Select one known workflow step")
    step = matching[0]
    if (
        step.status != "failed"
        or step.attempts != expected_attempt
        or not 0 < step.attempts < step.max_attempts
        or now.utcoffset() is None
        or (
            step.lease_until is not None
            and (step.lease_until.utcoffset() is None or step.lease_until > now)
        )
    ):
        raise ValueError("Step is not eligible for retry")
    retry = replace(step, status="retrying", attempts=step.attempts + 1, lease_until=None)
    return tuple(retry if entry.step_id == step_id else entry for entry in steps)
