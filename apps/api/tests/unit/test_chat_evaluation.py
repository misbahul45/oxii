from oxii.modules.copilot.evaluation import evaluate_feedback


def test_rating_never_authorizes_learning_or_counts_as_a_measured_outcome():
    run = {
        "id": "r",
        "events": [
            {"kind": "tool.completed", "seq": 4, "payload": {"id": "facts", "revenue": 18000}},
            {"kind": "assistant.text.delta", "seq": 5, "payload": {"text": "Omzet Rp20.000"}},
        ],
    }
    result = evaluate_feedback(run, {"rating": "up", "reason": ""})
    assert result["evidence"] == [4]
    assert result["check"] == "amount_not_in_evidence"
    assert result["hypothesis"]["status"] == "review_required"
    assert result["outcome"] is None
    assert result["activation"] == "inactive"
    run["events"][-1]["payload"]["text"] = "Omzet Rp18.000"
    result = evaluate_feedback(run, {"rating": "down", "reason": "Perhitungan salah"})
    assert result["check"] == "amount_matches_source"
    assert result["hypothesis"] is None
    assert evaluate_feedback(run, None) is None
