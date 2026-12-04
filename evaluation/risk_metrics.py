"""Precision and recall helpers for Mowafy F2 contract-risk labels."""
from __future__ import annotations

from collections.abc import Iterable


def label_precision_recall(
    predicted: Iterable[str], expected: Iterable[str]
) -> tuple[float, float]:
    """Calculate micro-style set precision and recall for one contract."""
    predicted_set = set(predicted)
    expected_set = set(expected)
    if not predicted_set and not expected_set:
        return 1.0, 1.0
    if not predicted_set:
        return 0.0, 0.0
    if not expected_set:
        return 0.0, 1.0
    true_positives = len(predicted_set & expected_set)
    precision = true_positives / len(predicted_set)
    recall = true_positives / len(expected_set)
    return precision, recall


def aggregate_contract_risk_metrics(records: Iterable[dict]) -> dict[str, float]:
    """Aggregate predicted versus expected missing-clause and risk labels."""
    precisions: list[float] = []
    recalls: list[float] = []
    for record in records:
        predicted = record.get("predicted_labels", [])
        expected = record.get("expected_labels", [])
        precision, recall = label_precision_recall(predicted, expected)
        precisions.append(precision)
        recalls.append(recall)

    precision = sum(precisions) / len(precisions) if precisions else 0.0
    recall = sum(recalls) / len(recalls) if recalls else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"precision": precision, "recall": recall, "f1": f1}
