"""Tests for auditpilot.tools.find_ghost_vendors."""

from __future__ import annotations

from auditpilot.tools import find_ghost_vendors
from tests._scoring import DATA_DIR, assert_tool_schema, score_against_ground_truth


def test_find_ghost_vendors_recall_and_precision() -> None:
    result = find_ghost_vendors(str(DATA_DIR))
    assert_tool_schema(result, "find_ghost_vendors")

    recall, _precision = score_against_ground_truth(
        "find_ghost_vendors",
        "ghost_vendor",
        result["flagged_ids"],
    )
    assert recall >= 0.90
    assert result["stats"]["missing_gstin_entries"] >= 5
