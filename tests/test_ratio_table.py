"""Tests for auditpilot.tools.ratio_table."""

from __future__ import annotations

import math

from auditpilot.tools import ratio_table
from tests._scoring import DATA_DIR, assert_tool_schema


def test_ratio_table_monthly_and_fy_ratios() -> None:
    result = ratio_table(str(DATA_DIR))
    assert_tool_schema(result, "ratio_table")

    stats = result["stats"]
    monthly = stats["monthly_ratios"]
    assert len(monthly) == 12
    assert monthly[0]["month"] == "2025-04"
    assert monthly[0]["mom_revenue_growth_pct"] is None
    assert monthly[-1]["month"] == "2026-03"
    assert monthly[-1]["mom_revenue_growth_pct"] is not None

    fy = stats["fy_summary"]
    assert fy["months_count"] == 12
    assert math.isclose(
        fy["gross_profit_inr"],
        fy["revenue_inr"] - fy["cogs_inr"],
        abs_tol=0.05,
    )
    assert math.isclose(
        fy["cogs_pct"] + fy["gross_margin_pct"],
        100.0,
        abs_tol=0.05,
    )
    loss_months = [m["month"] for m in monthly if m["ebitda_inr"] < 0 or m["net_profit_inr"] < 0]
    assert result["flagged_ids"] == sorted(loss_months)
