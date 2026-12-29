from dataclasses import replace
from datetime import date
from uuid import uuid4

import pytest

from oxii.modules.signals.decline import Metric, detect_decline

TENANT = uuid4()
BASE = Metric(TENANT, uuid4(), date(2026, 1, 1), date(2026, 1, 2), "IDR", "Asia/Jakarta", 90, 1)
NOW = replace(BASE, start=BASE.end, end=date(2026, 1, 3), value=60, source_version=2)


def test_decline_retains_both_sources_and_signed_change() -> None:
    result = detect_decline(TENANT, BASE, NOW)
    assert detect_decline(TENANT, replace(BASE, source_version=3), NOW) is not None
    assert result is not None
    assert (result.baseline, result.current, result.change) == (BASE, NOW, -30)
    assert detect_decline(TENANT, BASE, replace(NOW, value=90)) is None
    assert detect_decline(TENANT, BASE, replace(NOW, value=0)) is not None


@pytest.mark.parametrize(
    "base",
    [
        None,
        replace(BASE, tenant_id=uuid4()),
        replace(BASE, metric_id=uuid4()),
        replace(BASE, currency="USD"),
        replace(BASE, timezone="UTC"),
        replace(BASE, source_version=0),
        replace(BASE, start=date(2025, 12, 31)),
        replace(BASE, start=NOW.start, end=NOW.end),
    ],
)
def test_unusable_baseline_does_not_produce_a_signal(base: Metric | None) -> None:
    with pytest.raises(ValueError):
        detect_decline(TENANT, base, NOW)
