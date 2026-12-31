from oxii.modules.copilot.standard import discount_advice


def test_discount_rules_are_not_self_approving_and_use_only_confirmed_limits():
    assert discount_advice("Apa omzet hari ini?", []) is None
    proposal = discount_advice("Mulai sekarang diskon maksimal 15%.", [])
    assert proposal["status"] == "draft"
    assert proposal["limit"] == 15
    assert discount_advice("Terapkan diskon 20%", [])["status"] == "unverified"
    assert discount_advice("Terapkan diskon 20%", ["Diskon maksimal 15%."])["status"] == "blocked"
    assert (
        discount_advice("Terapkan diskon 10%", ["Diskon maksimal 15%."])["status"]
        == "needs_approval"
    )
    assert (
        discount_advice("Terapkan diskon 10%", ["Diskon maksimal 15%.", "Diskon maksimal 5%."])[
            "status"
        ]
        == "conflict"
    )
    assert discount_advice("Diskon maksimal 110%", [])["status"] == "invalid"
