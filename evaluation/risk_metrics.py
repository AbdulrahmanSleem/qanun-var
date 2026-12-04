"""Compare contract-review risk labels with specialist-labeled JSONL examples."""
import argparse
import json
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path

from agents.contract_review import run_agent
from shared.schemas import AgentRequest, Intent

RISK_LEVELS = ("high", "medium", "low")

# --- Merged from Main (Mowafy's Code) ---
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

# --- Merged from Moataz's Branch (PR #62) ---
def calculate_metrics(expected: Sequence[str], predicted: Sequence[str]) -> dict:
    """Return one-vs-rest precision/recall per label and macro/accuracy scores."""
    if len(expected) != len(predicted):
        raise ValueError("Expected and predicted label counts must match.")
    invalid_labels = {
        str(label)
        for label in (set(expected) | set(predicted)) - set(RISK_LEVELS)
    }
    if invalid_labels:
        raise ValueError(f"Unknown risk labels: {', '.join(sorted(invalid_labels))}")

    metrics = {}
    for label in RISK_LEVELS:
        true_positive = sum(actual == label and guess == label for actual, guess in zip(expected, predicted))
        false_positive = sum(actual != label and guess == label for actual, guess in zip(expected, predicted))
        false_negative = sum(actual == label and guess != label for actual, guess in zip(expected, predicted))
        precision = true_positive / (true_positive + false_positive) if true_positive + false_positive else 0.0
        recall = true_positive / (true_positive + false_negative) if true_positive + false_negative else 0.0
        metrics[label] = {
            "true_positive": true_positive,
            "false_positive": false_positive,
            "false_negative": false_negative,
            "support": true_positive + false_negative,
            "precision": round(precision, 4),
            "recall": round(recall, 4),
        }

    sample_count = len(expected)
    return {
        "sample_count": sample_count,
        "accuracy": round(
            sum(actual == guess for actual, guess in zip(expected, predicted)) / sample_count,
            4,
        ) if sample_count else 0.0,
        "macro_precision": round(sum(metrics[label]["precision"] for label in RISK_LEVELS) / len(RISK_LEVELS), 4),
        "macro_recall": round(sum(metrics[label]["recall"] for label in RISK_LEVELS) / len(RISK_LEVELS), 4),
        "by_label": metrics,
    }

def read_jsonl(path: Path) -> list[dict]:
    """Read and validate the line-oriented evaluation dataset."""
    records = []
    for line_number, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not raw_line.strip():
            continue
        try:
            record = json.loads(raw_line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON on line {line_number}: {exc.msg}") from exc
        if not isinstance(record, dict):
            raise TypeError(f"Line {line_number} must contain a JSON object.")
        records.append(record)
    if not records:
        raise ValueError("The evaluation dataset contains no records.")
    return records

def evaluate_records(records: Iterable[Mapping[str, object]]) -> dict:
    """Run F2 on each contract and compare its clause labels with supplied gold labels."""
    expected: list[str] = []
    predicted: list[str] = []
    contract_count = 0

    for line_number, record in enumerate(records, start=1):
        text = record.get("text")
        labels = record.get("labels")
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"Record {line_number} must contain non-empty contract text.")
        if not isinstance(labels, dict) or not labels:
            raise ValueError(f"Record {line_number} must contain a non-empty labels object.")

        contract_type = record.get("contract_type")
        party_role = record.get("party_role")
        request = AgentRequest(
            intent=Intent.CONTRACT_REVIEW,
            text=text,
            contract_type=contract_type if isinstance(contract_type, str) else None,
            party_role=party_role if isinstance(party_role, str) else None,
        )
        response = run_agent(request)
        report = response.artifacts.get("review_report")
        if response.status == "error" or not isinstance(report, dict):
            raise ValueError(f"Record {line_number} could not be reviewed: {response.error}")

        clause_predictions = {
            str(clause["number"]): clause["risk_level"]
            for clause in report["clauses"]
            if clause["number"] > 0
        }
        for clause_number, expected_label in labels.items():
            clause_key = str(clause_number)
            if clause_key not in clause_predictions:
                raise ValueError(
                    f"Record {line_number} has no detected clause numbered {clause_key}."
                )
            if not isinstance(expected_label, str):
                raise TypeError(f"Record {line_number} has a non-string risk label.")
            expected.append(expected_label)
            predicted.append(clause_predictions[clause_key])
        contract_count += 1

    if not expected:
        raise ValueError("The evaluation dataset contains no labeled clauses.")
    return {
        "contract_count": contract_count,
        "checklist_status": "draft_unsigned",
        "metrics": calculate_metrics(expected, predicted),
        "limitations": (
            "Results are preliminary while legal checklists remain unsigned; "
            "they do not establish legal accuracy."
        ),
    }

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path, help="Specialist-labeled JSONL dataset")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("evaluation/results.json"),
        help="Output JSON path (default: evaluation/results.json)",
    )
    arguments = parser.parse_args()

    try:
        report = evaluate_records(read_jsonl(arguments.dataset))
        arguments.output.parent.mkdir(parents=True, exist_ok=True)
        arguments.output.write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    except (OSError, TypeError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")
    print(f"Wrote {arguments.output}")

if __name__ == "__main__":
    main()