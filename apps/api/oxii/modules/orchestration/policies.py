"""Deterministic intent classification, routing and evaluation helpers."""

from __future__ import annotations

from typing import Any

from oxii.modules.orchestration.state import validate_reasoning_result

_INTENT_KEYWORDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "marketing",
        ("marketing", "campaign", "brand", "promotion", "audience", "kampanye", "promosi"),
    ),
    ("sales", ("sales", "lead", "pipeline", "deal", "revenue", "closing", "penjualan", "omzet")),
    (
        "finance",
        ("finance", "cash", "budget", "profit", "cost", "invoice", "margin", "harga", "biaya"),
    ),
    (
        "operations",
        ("operation", "inventory", "supply", "logistics", "process", "staff", "stok", "persediaan"),
    ),
    (
        "customer_intelligence",
        (
            "customer",
            "churn",
            "feedback",
            "satisfaction",
            "retention",
            "segment",
            "pelanggan",
            "retensi",
        ),
    ),
    (
        "business_strategy",
        ("strategy", "growth", "market", "competitor", "roadmap", "pasar", "pesaing"),
    ),
)


def classify_intent(task: str) -> str:
    lowered = task.lower()
    for intent, keywords in _INTENT_KEYWORDS:
        if any(keyword in lowered for keyword in keywords):
            return intent
    return "general"


def evaluate_result(result: dict[str, Any] | None, errors: list[dict[str, Any]]) -> dict[str, Any]:
    if errors or result is None:
        return {
            "status": "failed",
            "valid_structured_output": False,
            "issues": [error.get("code", "ERROR") for error in errors] or ["MISSING_RESULT"],
        }
    valid, output = validate_reasoning_result(result)
    if not valid or output is None:
        return {
            "status": "failed",
            "valid_structured_output": False,
            "issues": ["INVALID_STRUCTURED_OUTPUT"],
        }
    issues: list[str] = []
    if not output.key_points:
        issues.append("EMPTY_KEY_POINTS")
    if not output.recommended_actions:
        issues.append("EMPTY_RECOMMENDED_ACTIONS")
    return {
        "status": "completed",
        "valid_structured_output": True,
        "issues": issues,
        "is_mock": output.is_mock,
        "provider": output.provider,
        "model": output.model,
    }


def next_step_after_evaluation(
    evaluation: dict[str, Any],
    *,
    iteration_count: int,
    max_iterations: int,
) -> str:
    if evaluation.get("status") == "completed":
        return "persist_final_result"
    if evaluation.get("status") == "failed" and iteration_count < max_iterations:
        return "execute_reasoning"
    return "persist_final_result"
