from oxii.modules.copilot.response import local_answer


def test_local_mode_never_invents_a_value_or_simulates_a_provider() -> None:
    assert "belum cukup" in local_answer({"sources": []})
    assert "Rp30.000" in local_answer(
        {"revenue": 30000, "day": "2026-01-01", "timezone": "Asia/Jakarta"}
    )
    assert local_answer({"answer": "Tujuh hari."}) == "Tujuh hari."


def test_recheck_distinguishes_data_changes_from_disagreement():
    from oxii.modules.copilot.response import recheck

    data = {"day": "2026-01-01", "timezone": "Asia/Jakarta", "revenue": 100}
    previous = {"events": [{"kind": "tool.completed", "payload": {"id": "facts", **data}}]}
    assert recheck(previous, data)["status"] == "unchanged"
    assert recheck(previous, {**data, "revenue": 130})["delta"] == 30
    assert recheck(previous, {**data, "day": "2026-01-02"})["status"] == "incomparable"
    assert recheck(previous, {})["status"] == "incomparable"


def test_period_followup_recomputes_the_right_calendar_window():
    from datetime import date

    from oxii.modules.copilot.snapshot import period, resolve_followup

    day = date(2026, 1, 2)
    assert period("bulan lalu", day) == (date(2025, 12, 1), date(2025, 12, 31))
    assert period("minggu ini", day) == (date(2025, 12, 29), day)
    previous = {"events": [{"kind": "tool.completed", "payload": {"revenue": 55}}]}
    assert resolve_followup("Kalau bulan lalu?", previous) == "Omzet Kalau bulan lalu?"
    assert resolve_followup("Stok bulan lalu?", previous) == "Stok bulan lalu?"
    assert resolve_followup("Kalau bulan lalu?", {}) == "Kalau bulan lalu?"
