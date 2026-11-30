"""Vendor master & conflict-of-interest audit tools."""

from __future__ import annotations

from typing import Any

import pandas as pd

from ._helpers import make_result, read_employees_df, read_ledger_df, read_vendors_df


def vendor_bank_overlap(data_dir: str = "data") -> dict[str, Any]:
    """Identify vendors sharing bank accounts with employees and flag their ledger entries.

    Enforces Policy #7 (no vendor bank account may match an employee's personal bank
    account). Joins ``vendors.csv`` with ``employees.csv`` on ``bank_account``, then
    flags all ``ledger.csv`` ``entry_id`` rows paid to those conflicting vendors.

    Args:
        data_dir: Directory containing ``ledger.csv``, ``vendors.csv``, and ``employees.csv``.

    Returns:
        JSON-serialisable dict with keys ``test``, ``flagged_ids``, ``stats``, ``notes``.
    """
    ledger = read_ledger_df(data_dir)
    vendors = read_vendors_df(data_dir)
    employees = read_employees_df(data_dir)

    valid_vendors = vendors.loc[vendors["bank_account"] != "", ["vendor_id", "vendor_name", "bank_account"]]
    valid_emps = employees.loc[
        employees["bank_account"] != "", ["employee_id", "name", "department", "role", "bank_account"]
    ]
    overlaps = valid_vendors.merge(valid_emps, on="bank_account", how="inner")

    overlapping_vendor_ids = sorted(overlaps["vendor_id"].astype(str).unique().tolist())
    flagged_df = ledger.loc[ledger["vendor_id"].isin(overlapping_vendor_ids), ["entry_id", "vendor_id", "amount_inr"]]
    flagged_ids = flagged_df["entry_id"].astype(str).tolist()

    overlap_records = [
        {
            "vendor_id": str(row["vendor_id"]),
            "vendor_name": str(row["vendor_name"]),
            "employee_id": str(row["employee_id"]),
            "employee_name": str(row["name"]),
            "employee_role": str(row["role"]),
            "bank_account": str(row["bank_account"]),
        }
        for _, row in overlaps.sort_values("vendor_id").iterrows()
    ]

    stats: dict[str, Any] = {
        "vendors_checked": int(len(vendors)),
        "employees_checked": int(len(employees)),
        "overlapping_vendor_count": len(overlapping_vendor_ids),
        "overlapping_vendor_ids": overlapping_vendor_ids,
        "flagged_count": len(set(flagged_ids)),
        "total_flagged_amount_inr": round(float(flagged_df["amount_inr"].sum()), 2),
        "overlaps": overlap_records,
    }
    notes = [
        f"Compared {len(vendors)} vendor accounts against {len(employees)} employee accounts.",
        f"Detected {len(overlapping_vendor_ids)} vendor-employee bank overlaps affecting {len(set(flagged_ids))} ledger entries.",
    ]

    return make_result(
        test="vendor_bank_overlap",
        flagged_ids=flagged_ids,
        stats=stats,
        notes=notes,
    )


def find_ghost_vendors(
    data_dir: str = "data",
    max_days_since_created: int = 30,
    min_amount_inr: float = 100000.0,
) -> dict[str, Any]:
    """Detect payments to ghost or non-compliant vendors per Policy #6.

    Flags ledger entries paid to vendors with missing/invalid tax IDs (empty or non-15-char
    ``gstin``, or empty or non-10-char ``pan``), as well as large payments exceeding
    ``min_amount_inr`` within ``max_days_since_created`` days of vendor ``created_date``
    without VP Finance approval.

    Args:
        data_dir: Directory containing ``ledger.csv``, ``vendors.csv``, and ``employees.csv``.
        max_days_since_created: Day window after vendor onboarding requiring review (default: ``30``).
        min_amount_inr: Threshold in INR above which newly onboarded vendor payments are flagged
            (default: ``100000.0``).

    Returns:
        JSON-serialisable dict with keys ``test``, ``flagged_ids``, ``stats``, ``notes``.
    """
    ledger = read_ledger_df(data_dir)
    vendors = read_vendors_df(data_dir)
    employees = read_employees_df(data_dir)

    vendor_tx = ledger.loc[ledger["vendor_id"] != ""].copy()
    merged = vendor_tx.merge(
        vendors[["vendor_id", "vendor_name", "gstin", "pan", "created_date", "is_active"]],
        on="vendor_id",
        how="left",
    ).merge(
        employees[["employee_id", "role"]].rename(columns={"employee_id": "approved_by", "role": "approver_role"}),
        on="approved_by",
        how="left",
    )

    tx_dates = pd.to_datetime(merged["date"], format="%Y-%m-%d", errors="coerce")
    created_dates = pd.to_datetime(merged["created_date"], format="%Y-%m-%d", errors="coerce")
    days_since_created = (tx_dates - created_dates).dt.days

    missing_gstin = merged["gstin"].fillna("").str.len() != 15
    missing_pan = merged["pan"].fillna("").str.len() != 10
    recent_large = (
        (days_since_created >= 0)
        & (days_since_created <= max_days_since_created)
        & (merged["amount_inr"] > min_amount_inr)
        & (merged["approver_role"].fillna("") != "VP Finance")
    )
    ghost_mask = missing_gstin | missing_pan | recent_large

    flagged_df = merged.loc[ghost_mask].copy()
    flagged_df["days_since_created"] = days_since_created.loc[ghost_mask]
    flagged_ids = flagged_df["entry_id"].astype(str).tolist()

    ghost_vendors = sorted(flagged_df["vendor_id"].astype(str).unique().tolist())
    findings = [
        {
            "entry_id": str(row["entry_id"]),
            "vendor_id": str(row["vendor_id"]),
            "vendor_name": str(row["vendor_name"]),
            "gstin_present": len(str(row["gstin"])) == 15,
            "pan_present": len(str(row["pan"])) == 10,
            "days_since_created": int(row["days_since_created"]) if pd.notna(row["days_since_created"]) else None,
            "amount_inr": round(float(row["amount_inr"]), 2),
            "approver_role": str(row["approver_role"]),
        }
        for _, row in flagged_df.sort_values("entry_id").iterrows()
    ]

    stats: dict[str, Any] = {
        "vendor_entries_checked": int(len(merged)),
        "missing_gstin_entries": int(missing_gstin.sum()),
        "missing_pan_entries": int(missing_pan.sum()),
        "recent_large_unreviewed_entries": int(recent_large.sum()),
        "flagged_vendor_ids": ghost_vendors,
        "flagged_count": len(set(flagged_ids)),
        "total_flagged_amount_inr": round(float(flagged_df["amount_inr"].sum()), 2),
        "findings": findings,
    }
    notes = [
        f"Checked {len(merged)} vendor disbursements against vendor tax compliance and onboarding windows.",
        f"Flagged {len(set(flagged_ids))} entries across {len(ghost_vendors)} vendors totaling INR {stats['total_flagged_amount_inr']:,.2f}.",
    ]

    return make_result(
        test="find_ghost_vendors",
        flagged_ids=flagged_ids,
        stats=stats,
        notes=notes,
    )
