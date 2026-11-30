"""Tests for auditpilot.tools.benford_test."""

from __future__ import annotations

import math

from auditpilot.tools import benford_test
from tests._scoring import DATA_DIR, assert_tool_schema


def test_benford_test_distribution_and_stats() -> None:
    result = benford_test(str(DATA_DIR))
    assert_tool_schema(result, "benford_test")

    stats = result["stats"]
    assert stats["sample_size"] == 6000
    assert stats["degrees_of_freedom"] == 8
    digits = stats["digits"]
    assert list(digits.keys()) == [str(d) for d in range(1, 10)]
    assert sum(d["observed_count"] for d in digits.values()) == 6000
    assert math.isclose(sum(d["expected_pct"] for d in digits.values()), 100.0, abs_tol=0.05)
    assert stats["mad"] >= 0.0
    assert stats["chi_square"] >= 0.0
    assert stats["conformity"] in {
        "close_conformity",
        "acceptable_conformity",
        "marginally_acceptable_conformity",
        "nonconformity",
    }
