"""Tests for auditpilot.tools.load_ledger."""

from __future__ import annotations

import shutil
from pathlib import Path

import pandas as pd

from auditpilot.tools import load_ledger
from tests._scoring import DATA_DIR, assert_tool_schema


def test_load_ledger_summary_and_schema(tmp_path: Path) -> None:
    # Copy only ledger.csv (no ground_truth.csv) to prove tool never reads ground_truth.csv.
    shutil.copy2(DATA_DIR / "ledger.csv", tmp_path / "ledger.csv")

    result = load_ledger(str(tmp_path))
    assert_tool_schema(result, "load_ledger")

    assert result["flagged_ids"] == []
    stats = result["stats"]
    assert stats["required_columns_present"] is True
    assert stats["missing_columns"] == []
    assert stats["row_count"] == 6000
    assert stats["unique_entry_ids"] == 6000
    assert stats["date_min"] >= "2025-04-01"
    assert stats["date_max"] <= "2026-03-31"
    assert stats["total_amount_inr"] > 0
    assert stats["invalid_row_count"] == 0
    assert stats["unique_accounts"] == 14


def test_load_ledger_missing_column_reports_failed(tmp_path: Path) -> None:
    for fname in ("ledger.csv", "vendors.csv", "employees.csv", "trial_balance.csv", "financials.csv"):
        shutil.copy2(DATA_DIR / fname, tmp_path / fname)

    df = pd.read_csv(tmp_path / "ledger.csv", dtype=str, keep_default_na=False)
    df = df.drop(columns=["posted_by"])
    df.to_csv(tmp_path / "ledger.csv", index=False)

    result = load_ledger(str(tmp_path))
    assert result["test"] == "load_ledger"
    assert result["status"] == "FAILED"
    assert result["stats"]["required_columns_present"] is False
    assert result["stats"]["missing_columns"] == ["posted_by"]
    assert any("posted_by" in note for note in result["notes"])


def test_load_ledger_missing_file_reports_failed(tmp_path: Path) -> None:
    result = load_ledger(str(tmp_path))
    assert result["test"] == "load_ledger"
    assert result["status"] == "FAILED"
    assert result["stats"]["required_columns_present"] is False
    assert any("not found" in note.lower() for note in result["notes"])


def test_load_ledger_invalid_rows_reports_failed(tmp_path: Path) -> None:
    shutil.copy2(DATA_DIR / "ledger.csv", tmp_path / "ledger.csv")

    df = pd.read_csv(tmp_path / "ledger.csv", dtype=str, keep_default_na=False)
    bad_id = df.loc[0, "entry_id"]
    df.loc[0, "amount_inr"] = "-50"
    df.to_csv(tmp_path / "ledger.csv", index=False)

    result = load_ledger(str(tmp_path))
    assert result["test"] == "load_ledger"
    assert result["status"] == "FAILED"
    assert bad_id in result["flagged_ids"]
    assert result["stats"]["invalid_row_count"] == 1
    assert any("invalid" in note.lower() for note in result["notes"])
