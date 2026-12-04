import json

import pytest

from evaluation.risk_metrics import (
    calculate_metrics, 
    evaluate_records, 
    read_jsonl,
    aggregate_contract_risk_metrics,
    label_precision_recall,
)

# --- Tests from Main (Mowafy) ---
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

# --- Tests from Moataz (PR #62) ---
def test_calculate_metrics_returns_per_label_precision_and_recall():
    report = calculate_metrics(
        ["high", "medium", "low", "high"],
        ["high", "high", "low", "low"],
    )
    assert report["sample_count"] == 4
    assert report["accuracy"] == 0.5
    assert report["by_label"]["high"]["precision"] == 0.5
    assert report["by_label"]["high"]["recall"] == 0.5
    assert report["by_label"]["medium"]["recall"] == 0.0
    assert report["by_label"]["low"]["recall"] == 1.0

def test_calculate_metrics_rejects_mismatched_and_unknown_labels():
    with pytest.raises(ValueError, match="counts must match"):
        calculate_metrics(["high"], [])
    with pytest.raises(ValueError, match="Unknown risk labels"):
        calculate_metrics(["critical"], ["low"])

def test_evaluate_records_runs_review_and_marks_unsigned_limitations():
    report = evaluate_records(
        [
            {
                "contract_type": "employment",
                "party_role": "second",
                "text": "## عقد عمل\n## البند الأول: الأجر\nالأجر الشهري ................ جنيه.",
                "labels": {"1": "high"},
            }
        ]
    )
    assert report["contract_count"] == 1
    assert report["checklist_status"] == "draft_unsigned"
    assert report["metrics"]["by_label"]["high"]["recall"] == 1.0
    assert "preliminary" in report["limitations"]

def test_evaluate_records_rejects_unmatched_clause_label():
    with pytest.raises(ValueError, match="no detected clause numbered 99"):
        evaluate_records(
            [
                {
                    "contract_type": "nda",
                    "text": "اتفاقية عدم إفصاح عن المعلومات السرية.",
                    "labels": {"99": "low"},
                }
            ]
        )

def test_read_jsonl_requires_json_objects_and_records(tmp_path):
    dataset = tmp_path / "labels.jsonl"
    dataset.write_text(json.dumps({"text": "x"}) + "\n", encoding="utf-8")
    assert read_jsonl(dataset) == [{"text": "x"}]

    dataset.write_text("[]\n", encoding="utf-8")
    with pytest.raises(TypeError, match="JSON object"):
        read_jsonl(dataset)

    dataset.write_text("\n", encoding="utf-8")
    with pytest.raises(ValueError, match="no records"):
        read_jsonl(dataset)