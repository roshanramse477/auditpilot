"""Shared scoring and validation helpers for auditpilot.tools tests."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"


def assert_tool_schema(result: dict[str, Any], expected_test_name: str) -> None:
    """Assert the standard tool return schema and strict JSON serializability."""
    assert set(result.keys()) == {"test", "flagged_ids", "stats", "notes"}
    assert result["test"] == expected_test_name
    assert isinstance(result["flagged_ids"], list)
    assert all(isinstance(eid, str) for eid in result["flagged_ids"])
    assert isinstance(result["stats"], dict)
    assert isinstance(result["notes"], list)
    assert all(isinstance(note, str) for note in result["notes"])
    # Must serialize cleanly without custom encoders
    serialized = json.dumps(result)
    assert isinstance(serialized, str)


def load_ground_truth_ids(anomaly_type: str) -> set[str]:
    """Load expected entry_ids (or TB codes) for a given anomaly_type from ground_truth.csv."""
    gt_path = DATA_DIR / "ground_truth.csv"
    with gt_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        return {row["entry_id"] for row in reader if row["anomaly_type"] == anomaly_type}


def score_against_ground_truth(
    tool_name: str,
    anomaly_type: str,
    flagged_ids: list[str],
    min_recall: float = 0.90,
) -> tuple[float, float]:
    """Assert recall >= min_recall against ground_truth.csv and print precision & false alarms."""
    expected = load_ground_truth_ids(anomaly_type)
    predicted = set(flagged_ids)
    tp = len(predicted & expected)
    fp = len(predicted - expected)
    fn = len(expected - predicted)

    recall = tp / len(expected) if expected else 1.0
    precision = tp / len(predicted) if predicted else 0.0

    print(
        f"[{tool_name} -> {anomaly_type}] "
        f"TP={tp}/{len(expected)}, FP(false_alarms)={fp}, FN={fn}, "
        f"recall={recall:.2%}, precision={precision:.2%}"
    )
    assert recall >= min_recall, (
        f"{tool_name} recall {recall:.2%} < {min_recall:.0%} for {anomaly_type} "
        f"(missing: {sorted(expected - predicted)})"
    )
    return recall, precision
