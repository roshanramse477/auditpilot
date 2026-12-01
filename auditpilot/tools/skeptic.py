"""Deterministic helpers for the skeptic review loop."""

from __future__ import annotations

import copy
from typing import Any

from ._helpers import read_ledger_df

VALID_STATUSES = ("confirmed", "needs_evidence", "dropped")
PENDING = ("open", "needs_evidence")


def verify_entry_ids(entry_ids: list[str], data_dir: str = "data") -> dict[str, Any]:
    """Check that cited ledger entry_ids (ENT-xxxx) really exist in ledger.csv.

    Ids that do not start with ENT- (for example TB-5200 or a month) cannot be
    checked against the ledger; they are listed in stats.not_ledger_ids and are
    never treated as missing. Missing ids mean the finding cites evidence that
    does not exist.
    """
    ledger_ids = set(read_ledger_df(data_dir)["entry_id"].astype(str))
    ids = [str(e) for e in entry_ids]
    ledger_cited = [e for e in ids if e.startswith("ENT-")]
    missing = sorted(e for e in ledger_cited if e not in ledger_ids)
    return {
        "test": "verify_entry_ids",
        "flagged_ids": missing,
        "stats": {
            "checked_count": len(ledger_cited),
            "missing_count": len(missing),
            "not_ledger_ids": [e for e in ids if not e.startswith("ENT-")],
        },
        "notes": ["flagged_ids are cited ids that do NOT exist in the ledger."],
    }


def pending_findings(findings: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    """Findings that still need a skeptic decision (status open or needs_evidence)."""
    return [f for f in (findings or []) if f.get("status") in PENDING]


def dropped_appendix(findings: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    """Dropped findings with their reasons, for the memo appendix (nothing is deleted)."""
    return [
        {"id": f.get("id"), "title": f.get("title"), "entry_ids": f.get("entry_ids"), "reason": f.get("review_reason", "")}
        for f in (findings or [])
        if f.get("status") == "dropped"
    ]


def record_review(finding_id: str, status: str, reason: str, tool_context, data_dir: str = "data") -> dict[str, Any]:
    """Record the skeptic's decision for one finding in ranked_findings.

    status must be confirmed, needs_evidence or dropped, with a one-line reason.
    Code rule: if the finding cites an ENT- id that is not in the ledger, the
    status is forced to dropped whatever status was requested.
    """
    findings = copy.deepcopy(tool_context.state.get("ranked_findings") or [])
    target = next((f for f in findings if f.get("id") == finding_id), None)
    if target is None:
        return {"test": "record_review", "status": "FAILED", "flagged_ids": [], "stats": {}, "notes": [f"unknown finding id {finding_id}"]}
    if status not in VALID_STATUSES:
        return {"test": "record_review", "status": "FAILED", "flagged_ids": [], "stats": {}, "notes": [f"status must be one of {VALID_STATUSES}"]}

    missing = verify_entry_ids(target.get("entry_ids", []), data_dir)["flagged_ids"]
    final_status, final_reason = status, reason
    if missing:
        final_status = "dropped"
        final_reason = f"cited entry_ids not found in ledger: {', '.join(missing)}"
    target["status"] = final_status
    target["review_reason"] = final_reason
    tool_context.state["ranked_findings"] = findings
    return {
        "test": "record_review",
        "flagged_ids": missing,
        "stats": {"finding_id": finding_id, "final_status": final_status, "pending_count": len(pending_findings(findings))},
        "notes": [final_reason],
    }
