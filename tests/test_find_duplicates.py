"""Tests for auditpilot.tools.find_duplicates."""

from __future__ import annotations

import csv
from pathlib import Path

from auditpilot.tools import find_duplicates
from tests._scoring import DATA_DIR, assert_tool_schema, score_against_ground_truth


def test_find_duplicates_recall_and_precision() -> None:
    result = find_duplicates(str(DATA_DIR), date_window_days=3)
    assert_tool_schema(result, "find_duplicates")

    recall, _precision = score_against_ground_truth(
        "find_duplicates",
        "duplicate_payment",
        result["flagged_ids"],
    )
    assert recall >= 0.90
    assert result["stats"]["date_window_days"] == 3


def test_find_duplicates_catches_multi_day_window(tmp_path: Path) -> None:
    ledger_path = tmp_path / "ledger.csv"
    fieldnames = [
        "entry_id", "date", "posted_by", "approved_by",
        "account_code", "account_name", "vendor_id", "amount_inr", "description",
    ]
    rows = [
        {
            "entry_id": "ENT-0001", "date": "2025-05-10", "posted_by": "EMP-001", "approved_by": "EMP-003",
            "account_code": "5100", "account_name": "Freight & Logistics", "vendor_id": "VND-0001",
            "amount_inr": "12345.67", "description": "Original invoice",
        },
        {
            "entry_id": "ENT-0002", "date": "2025-05-13", "posted_by": "EMP-001", "approved_by": "EMP-003",
            "account_code": "5100", "account_name": "Freight & Logistics", "vendor_id": "VND-0001",
            "amount_inr": "12345.67", "description": "Duplicate 3 days later",
        },
        {
            "entry_id": "ENT-0003", "date": "2025-05-25", "posted_by": "EMP-001", "approved_by": "EMP-003",
            "account_code": "5100", "account_name": "Freight & Logistics", "vendor_id": "VND-0001",
            "amount_inr": "12345.67", "description": "12 days later outside 3-day window",
        },
    ]
    with ledger_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    res_window3 = find_duplicates(str(tmp_path), date_window_days=3)
    assert res_window3["flagged_ids"] == ["ENT-0001", "ENT-0002"]

    res_exact = find_duplicates(str(tmp_path), date_window_days=0)
    assert res_exact["flagged_ids"] == []
