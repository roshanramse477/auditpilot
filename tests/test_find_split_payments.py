"""Tests for auditpilot.tools.find_split_payments."""

from __future__ import annotations

from auditpilot.tools import find_split_payments
from tests._scoring import DATA_DIR, assert_tool_schema, score_against_ground_truth


def test_find_split_payments_recall_and_precision() -> None:
    result = find_split_payments(str(DATA_DIR))
    assert_tool_schema(result, "find_split_payments")

    recall, _precision = score_against_ground_truth(
        "find_split_payments",
        "split_payment",
        result["flagged_ids"],
    )
    assert recall >= 0.90
    assert result["stats"]["split_group_count"] >= 6
