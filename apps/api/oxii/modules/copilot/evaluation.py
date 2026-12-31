import re

from oxii.modules.workspace.operations import Data


def evaluate_feedback(run: Data, feedback: Data | None) -> Data | None:
    if not feedback:
        return None
    tools = [e for e in run["events"] if e["kind"] == "tool.completed"]
    text = "".join(
        e["payload"]["text"] for e in run["events"] if e["kind"] == "assistant.text.delta"
    )
    check = "not_assessed"
    hypothesis = None
    if len(tools) == 1 and "revenue" in tools[0]["payload"]:
        amounts = re.findall(r"\bRp\s*([0-9]+(?:\.[0-9]{3})*)(?![\d.,]\d)", text, re.I)
        if len(amounts) == 1 and len(amounts[0]) < 30:
            if int(amounts[0].replace(".", "")) == tools[0]["payload"]["revenue"]:
                check = "amount_matches_source"
            else:
                check = "amount_not_in_evidence"
                hypothesis = {
                    "status": "review_required",
                    "run_id": run["id"],
                    "question": "Apakah penyajian omzet mengubah nominal dari sumber?",
                }
    return {
        "evidence": [e["seq"] for e in tools],
        "check": check,
        "hypothesis": hypothesis,
        "outcome": None,
        "activation": "inactive",
        "perceived_usefulness": feedback["rating"],
    }
