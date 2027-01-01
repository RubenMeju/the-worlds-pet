"""Métricas de evaluación de aprendizaje (agregados y por caso).

Separación importante:
- modo canned: prueba el post-procesado del backend (canonicalización,
  dedupe, evidencia, partición); no mide al modelo.
- modo live: mide la extracción real con el proveedor configurado.
"""

from __future__ import annotations


def aggregate_learning_metrics(cases: list[dict]) -> dict:
    total_expected = sum(case["expected_claims"] for case in cases)
    total_actual = sum(case["actual_claims"] for case in cases)
    total_correct = sum(case["matched_claims"] for case in cases)
    total_deferred = sum(1 for case in cases if case["deferred"])
    silent = sum(case["silent_omission"] for case in cases)
    evidence_total = sum(case["evidence_total"] for case in cases)
    evidence_valid = sum(case["evidence_valid"] for case in cases)
    relation_ok = sum(case["relation_ok"] for case in cases)
    relation_total = sum(case["relation_total"] for case in cases)
    precision = (total_correct / total_actual) if total_actual else 1.0
    recall = (total_correct / total_expected) if total_expected else 1.0
    covered = total_correct + total_deferred
    coverage = (covered / total_expected) if total_expected else 1.0
    return {
        "cases": len(cases),
        "expected_claims": total_expected,
        "actual_claims": total_actual,
        "correct_claims": total_correct,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "coverage_covered": round(min(1.0, coverage), 4),
        "deferred_cases": total_deferred,
        "silent_omission": silent,
        "silent_omission_rate": round((silent / total_expected) if total_expected else 0.0, 4),
        "relation_accuracy": round((relation_ok / relation_total) if relation_total else 1.0, 4),
        "evidence_valid_rate": round(
            (evidence_valid / evidence_total) if evidence_total else 1.0, 4
        ),
    }


def meets_learning_slo(metrics: dict) -> dict[str, bool]:
    return {
        "precision>=0.90": metrics["precision"] >= 0.90,
        "coverage>=0.85": metrics["coverage_covered"] >= 0.85,
        "silent_omission<=0.05": metrics["silent_omission_rate"] <= 0.05,
        "relation_accuracy>=0.95": metrics["relation_accuracy"] >= 0.95,
        "evidence_valid=1.0": metrics["evidence_valid_rate"] >= 1.0,
    }


def aggregate_reasoning_metrics(cases: list[dict]) -> dict:
    total = len(cases)
    passed = sum(1 for case in cases if case["passed"])
    return {
        "cases": total,
        "passed": passed,
        "accuracy": round((passed / total) if total else 0.0, 4),
    }
