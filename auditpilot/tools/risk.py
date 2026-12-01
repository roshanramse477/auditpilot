"""Deterministic risk scoring: amount at risk, score, band and ranking."""

from __future__ import annotations

import json
import re
from typing import Any

from pydantic import ValidationError

from ._helpers import read_ledger_df
from auditpilot.schemas import Finding


def risk_band(score: int) -> str:
    """Heat-map band: low 1-6, medium 7-12, high 13-25."""
    if score <= 6:
        return "low"
    if score <= 12:
        return "medium"
    return "high"


def calculate_amount_at_risk(entry_ids: list[str], data_dir: str = "data") -> dict[str, Any]:
    """Sum amount_inr of the given ledger entry_ids (each counted once).

    Ids that are not ledger entries (for example TB-5200) are ignored and listed
    in stats.ignored_ids.
    """
    ledger = read_ledger_df(data_dir)
    wanted = sorted({str(e) for e in entry_ids})
    found = ledger[ledger["entry_id"].astype(str).isin(wanted)]
    matched = set(found["entry_id"].astype(str))
    return {
        "test": "calculate_amount_at_risk",
        "flagged_ids": sorted(matched),
        "stats": {
            "amount_at_risk_inr": round(float(found["amount_inr"].sum()), 2),
            "matched_count": len(matched),
            "ignored_ids": [e for e in wanted if e not in matched],
        },
        "notes": ["Computed with pandas from ledger.csv."],
    }


def _normalize(proposed: Any) -> list[dict[str, Any]]:
    """Accept a pydantic object, dict, list or JSON string and return a list of dicts."""
    if proposed is None:
        return []
    if hasattr(proposed, "model_dump"):
        proposed = proposed.model_dump()
    if isinstance(proposed, str):
        text = re.sub(r"^```(?:json)?|```$", "", proposed.strip(), flags=re.MULTILINE).strip()
        try:
            proposed = json.loads(text)
        except json.JSONDecodeError:
            return []
    if isinstance(proposed, dict):
        proposed = proposed.get("findings", [])
    if not isinstance(proposed, list):
        return []
    return [p.model_dump() if hasattr(p, "model_dump") else p for p in proposed if isinstance(p, (dict,)) or hasattr(p, "model_dump")]


def rank_findings(proposed: Any, data_dir: str = "data") -> dict[str, list[dict[str, Any]]]:
    """Turn proposed findings into scored, ranked Finding dicts.

    amount_at_risk_inr, score and risk_band are computed here, never by the model.
    Findings with no entry_ids or invalid likelihood/impact go to 'rejected' with a reason.
    """
    ranked: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    for item in _normalize(proposed):
        ids = [str(e) for e in (item.get("entry_ids") or [])]
        try:
            likelihood, impact = int(item.get("likelihood")), int(item.get("impact"))
            amount = calculate_amount_at_risk(ids, data_dir)["stats"]["amount_at_risk_inr"] if ids else 0.0
            finding = Finding(
                id=str(item.get("id", "")),
                category=str(item.get("category", "")),
                title=str(item.get("title", "")),
                entry_ids=ids,
                evidence=[str(e) for e in (item.get("evidence") or [])],
                amount_at_risk_inr=amount,
                likelihood=likelihood,
                impact=impact,
                score=likelihood * impact,
                risk_band=risk_band(likelihood * impact),
                rationale=str(item.get("rationale", "")),
            )
            ranked.append(finding.model_dump())
        except (ValidationError, TypeError, ValueError) as exc:
            rejected.append({"finding": item, "reason": f"{type(exc).__name__}: {str(exc)[:160]}"})
    ranked.sort(key=lambda f: (-f["score"], -f["amount_at_risk_inr"], f["id"]))
    return {"ranked": ranked, "rejected": rejected}
