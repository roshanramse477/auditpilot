"""Tests for auditpilot.tools.vendor_bank_overlap."""

from __future__ import annotations

from auditpilot.tools import vendor_bank_overlap
from tests._scoring import DATA_DIR, assert_tool_schema, score_against_ground_truth


def test_vendor_bank_overlap_recall_and_precision() -> None:
    result = vendor_bank_overlap(str(DATA_DIR))
    assert_tool_schema(result, "vendor_bank_overlap")

    recall, _precision = score_against_ground_truth(
        "vendor_bank_overlap",
        "shared_bank_account",
        result["flagged_ids"],
    )
    assert recall >= 0.90
    assert result["stats"]["overlapping_vendor_count"] == 3
