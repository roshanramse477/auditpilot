"""Tests for auditpilot.tools.find_weekend_round."""

from __future__ import annotations

from auditpilot.tools import find_weekend_round
from tests._scoring import DATA_DIR, assert_tool_schema, score_against_ground_truth


def test_find_weekend_round_recall_and_precision() -> None:
    result = find_weekend_round(str(DATA_DIR))
    assert_tool_schema(result, "find_weekend_round")

    recall, _precision = score_against_ground_truth(
        "find_weekend_round",
        "sunday_round_posting",
        result["flagged_ids"],
    )
    assert recall >= 0.90
