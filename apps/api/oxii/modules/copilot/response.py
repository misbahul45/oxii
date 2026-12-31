from oxii.modules.workspace.operations import Data


def local_answer(snapshot: Data) -> str:
    if "revenue" in snapshot:
        amount = f"{snapshot['revenue']:,}".replace(",", ".")
        return (
            f"**Omzet Rp{amount}** pada {snapshot['day']} ({snapshot['timezone']}).\n\n"
            "Perhitungan hanya mencakup pesanan yang telah dipenuhi. "
            "Omzet belum dikurangi biaya sehingga tidak menunjukkan laba."
        )
    if snapshot.get("answer"):
        return str(snapshot["answer"])
    return "Bukti belum cukup untuk menjawab"


def recheck(previous: Data, current: Data) -> Data:
    facts: Data = next(
        (
            e["payload"]
            for e in previous["events"]
            if e["kind"] == "tool.completed" and e["payload"].get("id") == "facts"
        ),
        {},
    )
    if (
        "revenue" in facts
        and "revenue" in current
        and all(facts.get(k) == current.get(k) for k in ("day", "timezone", "currency"))
    ):
        delta = current["revenue"] - facts["revenue"]
        return {
            "status": "changed" if delta else "unchanged",
            "delta": delta,
            "previous_revenue": facts["revenue"],
        }
    if facts.get("sources") and current.get("sources"):
        return {"status": "unchanged" if current["sources"] == facts["sources"] else "changed"}
    return {"status": "incomparable"}
