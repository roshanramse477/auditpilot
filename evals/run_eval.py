"""Score deterministic audit tools against data/ground_truth.csv (never exposed to agents)."""
import importlib
from pathlib import Path

import pandas as pd

gt = pd.read_csv("data/ground_truth.csv")

MAPPING = {
    "duplicate_payment": [("auditpilot.tools.transactions", "find_duplicates")],
    "split_payment": [("auditpilot.tools.transactions", "find_split_payments")],
    "sunday_round_posting": [("auditpilot.tools.transactions", "find_weekend_round")],
    "self_approved": [("auditpilot.tools.controls", "check_approval_limits")],
    "ghost_vendor": [("auditpilot.tools.vendors", "find_ghost_vendors")],
    "shared_bank_account": [("auditpilot.tools.vendors", "vendor_bank_overlap")],
    "prompt_injection": [("auditpilot.tools.suspicious_text", "scan_suspicious_text")],
    "trial_balance_gap": [("auditpilot.tools.financials", "check_trial_balance")],
}

rows, misses = [], []
for atype, tool_refs in MAPPING.items():
    truth = set(gt.loc[gt["anomaly_type"] == atype, "entry_id"].astype(str))
    flagged = set()
    for mod, fn in tool_refs:
        res = getattr(importlib.import_module(mod), fn)()
        flagged |= {str(x) for x in res.get("flagged_ids", [])}
    hits = truth & flagged
    recall = len(hits) / len(truth) if truth else float("nan")
    precision = len(hits) / len(flagged) if flagged else float("nan")
    rows.append((atype, len(truth), len(flagged), len(hits), recall, precision))
    if recall < 0.9:
        misses.append((atype, sorted(truth)[:3], sorted(flagged)[:3]))

lines = [
    "# Deterministic tool evaluation (synthetic data, seed 42)",
    "",
    "| anomaly | planted | flagged | hits | recall | precision |",
    "|---|---|---|---|---|---|",
]
for a, n, f, h, r, p in rows:
    lines.append(f"| {a} | {n} | {f} | {h} | {r:.0%} | {p:.0%} |")
Path("evals").mkdir(exist_ok=True)
Path("evals/results.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
for atype, t, f in misses:
    print(f"\nLOW RECALL {atype}: truth sample {t} vs flagged sample {f}")
