"""Tests for contract-risk precision and recall helpers."""

from evaluation.risk_metrics import (
    aggregate_contract_risk_metrics,
    label_precision_recall,
)


def test_label_precision_recall_perfect_match():
    precision, recall = label_precision_recall(["a", "b"], ["a", "b"])
    assert precision == 1.0
    assert recall == 1.0


def test_label_precision_recall_extra_and_missing_labels():
    precision, recall = label_precision_recall(["a", "x"], ["a", "b"])
    assert precision == 0.5
    assert recall == 0.5


def test_empty_contract_labels_are_a_perfect_match():
    assert label_precision_recall([], []) == (1.0, 1.0)


def test_aggregate_contract_risk_metrics():
    metrics = aggregate_contract_risk_metrics([
        {"predicted_labels": ["a"], "expected_labels": ["a"]},
        {"predicted_labels": [], "expected_labels": ["b"]},
    ])
    assert metrics["precision"] == 0.5
    assert metrics["recall"] == 0.5
    assert metrics["f1"] == 0.5
