"""Tests for auditpilot.tools.load_ledger."""

from __future__ import annotations

import shutil
from pathlib import Path

from auditpilot.tools import load_ledger
from tests._scoring import DATA_DIR, assert_tool_schema


def test_load_ledger_summary_and_schema(tmp_path: Path) -> None:
    # Copy only ledger.csv (no ground_truth.csv) to prove tool never reads ground_truth.csv.
    shutil.copy2(DATA_DIR / "ledger.csv", tmp_path / "ledger.csv")

    result = load_ledger(str(tmp_path))
    assert_tool_schema(result, "load_ledger")

    assert result["flagged_ids"] == []
    stats = result["stats"]
    assert stats["row_count"] == 6000
    assert stats["unique_entry_ids"] == 6000
    assert stats["date_min"] >= "2025-04-01"
    assert stats["date_max"] <= "2026-03-31"
    assert stats["total_amount_inr"] > 0
    assert stats["invalid_row_count"] == 0
    assert stats["unique_accounts"] == 14
