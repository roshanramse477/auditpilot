"""Tests for auditpilot.tools.check_approval_limits."""

from __future__ import annotations

import csv
import shutil
from pathlib import Path

from auditpilot.tools import check_approval_limits
from tests._scoring import DATA_DIR, assert_tool_schema, score_against_ground_truth


def test_check_approval_limits_recall_and_precision() -> None:
    result = check_approval_limits(str(DATA_DIR))
    assert_tool_schema(result, "check_approval_limits")

    recall, _precision = score_against_ground_truth(
        "check_approval_limits",
        "self_approved",
        result["flagged_ids"],
    )
    assert recall >= 0.90


def test_check_approval_limits_flags_over_limit_and_unknown_approver(tmp_path: Path) -> None:
    shutil.copy2(DATA_DIR / "employees.csv", tmp_path / "employees.csv")
    fieldnames = [
        "entry_id", "date", "posted_by", "approved_by",
        "account_code", "account_name", "vendor_id", "amount_inr", "description",
    ]
    # EMP-001 has limit 25000.00
    rows = [
        {
            "entry_id": "ENT-0001", "date": "2025-05-01", "posted_by": "EMP-002", "approved_by": "EMP-001",
            "account_code": "5100", "account_name": "Freight & Logistics", "vendor_id": "VND-0001",
            "amount_inr": "30000.00", "description": "Exceeds Tier 1 limit",
        },
        {
            "entry_id": "ENT-0002", "date": "2025-05-02", "posted_by": "EMP-002", "approved_by": "EMP-999",
            "account_code": "5100", "account_name": "Freight & Logistics", "vendor_id": "VND-0001",
            "amount_inr": "1000.00", "description": "Unknown approver",
        },
        {
            "entry_id": "ENT-0003", "date": "2025-05-03", "posted_by": "EMP-002", "approved_by": "EMP-001",
            "account_code": "5100", "account_name": "Freight & Logistics", "vendor_id": "VND-0001",
            "amount_inr": "20000.00", "description": "Compliant posting",
        },
    ]
    with (tmp_path / "ledger.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    result = check_approval_limits(str(tmp_path))
    assert result["flagged_ids"] == ["ENT-0001", "ENT-0002"]
    assert result["stats"]["over_limit_ids"] == ["ENT-0001"]
    assert result["stats"]["unknown_approver_ids"] == ["ENT-0002"]
