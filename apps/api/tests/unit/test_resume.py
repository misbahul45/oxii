from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from oxii.modules.execution.resume import Step, retry_step

NOW = datetime.now(UTC)
DONE = Step(uuid4(), "completed", 1, 3, None)
FAILED = Step(uuid4(), "failed", 1, 3, None)


def test_resume_preserves_completed_steps_and_consumes_one_attempt() -> None:
    result = retry_step((DONE, FAILED), FAILED.step_id, expected_attempt=1, now=NOW)
    assert result == (DONE, replace(FAILED, status="retrying", attempts=2))
    with pytest.raises(ValueError):
        retry_step(result, FAILED.step_id, expected_attempt=1, now=NOW)


@pytest.mark.parametrize(
    "step",
    [
        replace(FAILED, status="unknown"),
        replace(FAILED, status="completed"),
        replace(FAILED, attempts=2),
        replace(FAILED, max_attempts=1),
        replace(FAILED, lease_until=NOW + timedelta(seconds=1)),
    ],
)
def test_retry_is_denied_before_claim(step: Step) -> None:
    with pytest.raises(ValueError):
        retry_step((DONE, step), step.step_id, expected_attempt=1, now=NOW)
