"""Tests for auditpilot.tools.check_trial_balance."""

from __future__ import annotations

from auditpilot.tools import check_trial_balance
from tests._scoring import DATA_DIR, assert_tool_schema, score_against_ground_truth


def test_check_trial_balance_detects_tb_5200() -> None:
    result = check_trial_balance(str(DATA_DIR))
    assert_tool_schema(result, "check_trial_balance")

    recall, precision = score_against_ground_truth(
        "check_trial_balance",
        "trial_balance_gap",
        result["flagged_ids"],
    )
    assert result["flagged_ids"] == ["TB-5200"]
    assert recall == 1.0
    assert precision == 1.0
    assert abs(result["stats"]["total_imbalance_inr"] - 145000.00) <= 0.01
    assert result["stats"]["mismatch_count"] == 1
