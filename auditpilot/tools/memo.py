"""Deterministic memo builder, number check and human sign-off gate."""

from __future__ import annotations

import json
import re
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from .financials import check_trial_balance
from .ledger import load_ledger
from .skeptic import dropped_appendix

MEMO_PATH = "docs/audit_memo.md"
SIGNOFF_PATH = "docs/signoff.json"
COMPANY = "Kaveri Precision Components Pvt. Ltd. (fictional)"
_STATUS_RE = re.compile(r"^\*\*Status:\*\* (DRAFT|FINAL|REJECTED)", re.MULTILINE)
_SKIP_RE = re.compile(r"\b[A-Z]{2,4}-\d+\b|\b\d{4}-\d{2}(?:-\d{2})?\b")
_NUM_RE = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?")


def _normalize(raw: str) -> str:
    text = raw.rstrip(",").replace(",", "")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text or "0"


def extract_amounts(text: str) -> set[str]:
    """Numbers that look like amounts (comma, decimal point or 4+ digits); ids and dates are ignored."""
    cleaned = _SKIP_RE.sub(" ", text)
    found = set()
    for raw in _NUM_RE.findall(cleaned):
        digits = raw.rstrip(",")
        if "," in digits or "." in digits or len(digits.replace(",", "")) >= 4:
            found.add(_normalize(raw))
    return found


def memo_corpus(state: dict[str, Any], data_dir: str = "data") -> str:
    """Everything the memo's numbers are allowed to come from: tool outputs and specialist reports in state."""
    parts = [json.dumps(load_ledger(data_dir), default=str), json.dumps(check_trial_balance(data_dir), default=str)]
    for key in ("data_profile", "anomaly_findings", "vendor_findings", "ratio_findings", "policy_findings", "ranked_findings", "rejected_findings"):
        parts.append(json.dumps(state.get(key), default=str))
    return "\n".join(parts)


def check_memo_numbers(memo: str, corpus: str) -> dict[str, Any]:
    """Every amount in the memo must appear in tool output. Returns the unsupported ones."""
    allowed = extract_amounts(corpus)
    unsupported = sorted(n for n in extract_amounts(memo) if n not in allowed)
    return {"ok": not unsupported, "unsupported": unsupported}


def _inr(value: float) -> str:
    return f"INR {float(value):,.2f}"


def _fmt(value: Any) -> str:
    if isinstance(value, float):
        return f"{value:,.2f}"
    if isinstance(value, int) and not isinstance(value, bool):
        return f"{value:,}"
    return str(value)


def _section(narrative: Any, title: str) -> str:
    match = re.search(rf"##\s*{re.escape(title)}\s*\n(.*?)(?=\n##\s|\Z)", str(narrative or ""), re.S | re.I)
    return match.group(1).strip() if match else "Not provided by the report agent."


def _finding_block(rank: int, f: dict[str, Any]) -> list[str]:
    lines = [
        f"### {rank}. {f.get('id')} - {f.get('title')}",
        f"- Category: {f.get('category')}",
        f"- Risk: score {f.get('score')} ({f.get('risk_band')}), likelihood {f.get('likelihood')} x impact {f.get('impact')}",
        f"- Amount at risk: {_inr(f.get('amount_at_risk_inr', 0))}",
        f"- Evidence ids: {', '.join(f.get('entry_ids', []))}",
        f"- Evidence: {'; '.join(f.get('evidence', []))}",
        f"- Rationale: {f.get('rationale')}",
    ]
    if f.get("review_reason"):
        lines.append(f"- Skeptic review: {f['review_reason']}")
    return lines + [""]


def build_memo(state: dict[str, Any], narrative: Any = None, data_dir: str = "data") -> str:
    """Assemble the DRAFT memo. Structure and every figure come from code and tool output."""
    findings = sorted(state.get("ranked_findings") or [], key=lambda f: (-f.get("score", 0), f.get("id", "")))
    confirmed = [f for f in findings if f.get("status") == "confirmed"]
    pending = [f for f in findings if f.get("status") in ("open", "needs_evidence")]
    ledger_stats = load_ledger(data_dir).get("stats", {})
    tb_stats = check_trial_balance(data_dir).get("stats", {})

    lines = [
        "# AuditPilot Audit Memo",
        f"**Entity:** {COMPANY}, FY 2025-26",
        "**Status:** DRAFT",
        f"**Generated:** {date.today().isoformat()}",
        "",
        "> DRAFT prepared by AI agents on synthetic data. It is not final until a human reviewer approves it.",
        "<!--NUMBER_CHECK-->",
        "",
        "## 1. Scope and Data",
    ]
    for key in ("row_count", "invalid_row_count", "date_min", "date_max"):
        if key in ledger_stats:
            lines.append(f"- {key}: {_fmt(ledger_stats[key])}")
    for key in ("total_debit_inr", "total_credit_inr", "total_imbalance_inr", "mismatch_count"):
        if key in tb_stats:
            lines.append(f"- {key}: {_fmt(tb_stats[key])}")
    lines += ["", "## 2. Executive Summary", _section(narrative, "Executive Summary"), "",
              f"## 3. Confirmed Findings ({len(confirmed)}, ranked by score)", ""]
    for rank, f in enumerate(confirmed, 1):
        lines += _finding_block(rank, f)
    if not confirmed:
        lines += ["No findings were confirmed by the skeptic review.", ""]
    lines += [f"## 4. Findings Pending Evidence ({len(pending)})", ""]
    for rank, f in enumerate(pending, 1):
        lines += _finding_block(rank, f)
    if not pending:
        lines += ["None.", ""]
    lines += ["## 5. Recommended Actions", _section(narrative, "Recommended Actions"), "",
              "## 6. Limitations",
              "- Prototype built on a fictional company and synthetic data; not an audit methodology.",
              "- Tests are screening procedures; flagged items need human investigation before any conclusion.",
              "- LLM steps are non-deterministic; amounts and scores are computed by code from tool output.",
              "", "## Appendix A: Dropped Findings"]
    dropped = dropped_appendix(findings)
    for d in dropped:
        lines.append(f"- {d['id']} - {d['title']} ({', '.join(d['entry_ids'] or [])}): {d['reason']}")
    if not dropped:
        lines.append("None.")
    return "\n".join(lines) + "\n"


def write_memo(memo: str, path: str = MEMO_PATH) -> str:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(memo, encoding="utf-8")
    return str(target)


def read_status(path: str = MEMO_PATH) -> str:
    match = _STATUS_RE.search(Path(path).read_text(encoding="utf-8"))
    return match.group(1) if match else "UNKNOWN"


def apply_signoff(decision: str, reviewer: str, comment: str = "", path: str = MEMO_PATH, signoff_path: str = SIGNOFF_PATH) -> dict[str, Any]:
    """Human sign-off. approve -> FINAL, request_changes -> stays DRAFT, reject -> REJECTED.

    Only a DRAFT memo can be signed off, and only 'approve' makes it FINAL.
    """
    if decision not in ("approve", "request_changes", "reject"):
        raise ValueError("decision must be approve, request_changes or reject")
    if not reviewer or not reviewer.strip():
        raise ValueError("reviewer name is required")
    status = read_status(path)
    if status != "DRAFT":
        raise ValueError(f"memo status is {status}; only a DRAFT memo can be signed off")

    new_status = {"approve": "FINAL", "request_changes": "DRAFT", "reject": "REJECTED"}[decision]
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    text = Path(path).read_text(encoding="utf-8")
    text = _STATUS_RE.sub(f"**Status:** {new_status}", text, count=1)
    text += f"\n## Sign-off\n- Decision: {decision}\n- Reviewer: {reviewer.strip()}\n- Time (UTC): {stamp}\n- Comment: {comment.strip() or 'none'}\n"
    Path(path).write_text(text, encoding="utf-8")

    record = {"decision": decision, "status": new_status, "reviewer": reviewer.strip(), "time_utc": stamp, "comment": comment.strip()}
    log = Path(signoff_path)
    log.parent.mkdir(parents=True, exist_ok=True)
    history = json.loads(log.read_text()) if log.exists() else []
    history.append(record)
    log.write_text(json.dumps(history, indent=2), encoding="utf-8")
    return record
