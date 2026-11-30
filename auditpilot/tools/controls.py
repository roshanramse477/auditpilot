"""Internal control checks: approval matrix limits and segregation of duties."""

from __future__ import annotations

from typing import Any

from ._helpers import make_result, read_employees_df, read_ledger_df


def check_approval_limits(data_dir: str = "data") -> dict[str, Any]:
    """Check approval limits and segregation of duties across all ledger postings.

    Enforces Policy #2 (approver's ``approval_limit_inr`` must meet or exceed ``amount_inr``)
    and Policy #3 (``posted_by`` must not equal ``approved_by``). Also flags postings
    referencing unknown approvers not present in ``employees.csv``.

    Args:
        data_dir: Directory containing ``ledger.csv`` and ``employees.csv`` (default: ``"data"``).

    Returns:
        JSON-serialisable dict with keys ``test``, ``flagged_ids``, ``stats``, ``notes``.
    """
    ledger = read_ledger_df(data_dir)
    employees = read_employees_df(data_dir)

    emp_lookup = employees[["employee_id", "name", "role", "approval_limit_inr"]].rename(
        columns={"employee_id": "approved_by", "name": "approver_name", "role": "approver_role"}
    )
    merged = ledger.merge(emp_lookup, on="approved_by", how="left")

    self_approved_mask = merged["posted_by"] == merged["approved_by"]
    unknown_approver_mask = merged["approval_limit_inr"].isna()
    over_limit_mask = (~unknown_approver_mask) & (merged["amount_inr"] > merged["approval_limit_inr"])

    any_violation = self_approved_mask | unknown_approver_mask | over_limit_mask

    self_approved_ids = sorted(merged.loc[self_approved_mask, "entry_id"].astype(str).tolist())
    unknown_approver_ids = sorted(merged.loc[unknown_approver_mask, "entry_id"].astype(str).tolist())
    over_limit_ids = sorted(merged.loc[over_limit_mask, "entry_id"].astype(str).tolist())
    flagged_ids = sorted(merged.loc[any_violation, "entry_id"].astype(str).tolist())

    stats: dict[str, Any] = {
        "entries_checked": int(len(merged)),
        "self_approved_count": len(self_approved_ids),
        "over_limit_count": len(over_limit_ids),
        "unknown_approver_count": len(unknown_approver_ids),
        "flagged_count": len(flagged_ids),
        "self_approved_ids": self_approved_ids,
        "over_limit_ids": over_limit_ids,
        "unknown_approver_ids": unknown_approver_ids,
    }

    notes = [
        f"Checked {len(merged)} entries against {len(employees)} employee approval profiles.",
        f"Self-approved entries (posted_by == approved_by): {len(self_approved_ids)}.",
        f"Approval-limit breaches: {len(over_limit_ids)}; unknown approvers: {len(unknown_approver_ids)}.",
    ]

    return make_result(
        test="check_approval_limits",
        flagged_ids=flagged_ids,
        stats=stats,
        notes=notes,
    )
