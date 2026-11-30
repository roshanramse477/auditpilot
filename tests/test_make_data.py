"""Verification tests for scripts/make_data.py and generated FY 2025-26 data."""

from __future__ import annotations

import csv
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = ROOT / "scripts" / "make_data.py"
DATA_DIR = ROOT / "data"

EXPECTED_FILES = (
    "ledger.csv",
    "vendors.csv",
    "employees.csv",
    "trial_balance.csv",
    "financials.csv",
    "policy.md",
    "ground_truth.csv",
)

EXPECTED_ANOMALY_COUNTS = {
    "duplicate_payment": 10,
    "split_payment": 18,
    "ghost_vendor": 5,
    "shared_bank_account": 3,
    "self_approved": 8,
    "sunday_round_posting": 12,
    "trial_balance_gap": 1,
    "prompt_injection": 4,
}


def _read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        assert reader.fieldnames is not None
        return list(reader.fieldnames), list(reader)


def test_generated_files_exist_and_schemas_match() -> None:
    for fname in EXPECTED_FILES:
        assert (DATA_DIR / fname).is_file(), f"Missing {fname} in data/"

    ledger_cols, ledger = _read_csv(DATA_DIR / "ledger.csv")
    assert ledger_cols == [
        "entry_id",
        "date",
        "posted_by",
        "approved_by",
        "account_code",
        "account_name",
        "vendor_id",
        "amount_inr",
        "description",
    ]
    assert len(ledger) == 6000
    for row in ledger:
        tx_date = date.fromisoformat(row["date"])
        assert date(2025, 4, 1) <= tx_date <= date(2026, 3, 31)
        assert float(row["amount_inr"]) > 0

    vendor_cols, vendors = _read_csv(DATA_DIR / "vendors.csv")
    assert {"gstin", "pan", "bank_account", "created_date"}.issubset(vendor_cols)
    assert len(vendors) == 120

    _, employees = _read_csv(DATA_DIR / "employees.csv")
    assert len(employees) == 40

    _, financials = _read_csv(DATA_DIR / "financials.csv")
    assert len(financials) == 12
    assert [r["month"] for r in financials] == [
        "2025-04", "2025-05", "2025-06", "2025-07", "2025-08", "2025-09",
        "2025-10", "2025-11", "2025-12", "2026-01", "2026-02", "2026-03",
    ]

    policy_text = (DATA_DIR / "policy.md").read_text(encoding="utf-8")
    assert "Approval Matrix" in policy_text
    assert "1." in policy_text and "2." in policy_text


def test_ground_truth_counts_and_planted_anomalies() -> None:
    gt_cols, gt_rows = _read_csv(DATA_DIR / "ground_truth.csv")
    assert gt_cols == ["entry_id", "anomaly_type"]

    counts = Counter(r["anomaly_type"] for r in gt_rows)
    assert dict(counts) == EXPECTED_ANOMALY_COUNTS

    _, ledger = _read_csv(DATA_DIR / "ledger.csv")
    _, vendors = _read_csv(DATA_DIR / "vendors.csv")
    _, employees = _read_csv(DATA_DIR / "employees.csv")
    _, trial_balance = _read_csv(DATA_DIR / "trial_balance.csv")

    ledger_by_id = {r["entry_id"]: r for r in ledger}
    vendor_by_id = {r["vendor_id"]: r for r in vendors}
    gt_by_type: dict[str, list[str]] = defaultdict(list)
    for r in gt_rows:
        gt_by_type[r["anomaly_type"]].append(r["entry_id"])

    # 1. Duplicate payments: 10 entries matching another ledger row on vendor, amount, date
    dup_ids = set(gt_by_type["duplicate_payment"])
    assert len(dup_ids) == 10
    for eid in dup_ids:
        row = ledger_by_id[eid]
        matches = [
            r for r in ledger
            if r["entry_id"] != eid
            and r["vendor_id"] == row["vendor_id"]
            and r["amount_inr"] == row["amount_inr"]
            and r["date"] == row["date"]
        ]
        assert len(matches) >= 1

    # 2. Split payments: 6 groups of 3 just under Rs 50,000
    split_groups: dict[tuple[str, str], list[float]] = defaultdict(list)
    for eid in gt_by_type["split_payment"]:
        row = ledger_by_id[eid]
        amt = float(row["amount_inr"])
        assert 45000.0 <= amt < 50000.0
        split_groups[(row["vendor_id"], row["date"])].append(amt)
    assert len(split_groups) == 6
    assert all(len(v) == 3 and sum(v) > 100000.0 for v in split_groups.values())

    # 3. Ghost vendors: empty GSTIN and created_date within 30 days before large payment
    empty_gstin_vendors = {v["vendor_id"] for v in vendors if v["gstin"] == ""}
    assert len(empty_gstin_vendors) == 5
    for eid in gt_by_type["ghost_vendor"]:
        row = ledger_by_id[eid]
        v = vendor_by_id[row["vendor_id"]]
        assert v["gstin"] == ""
        days_diff = (date.fromisoformat(row["date"]) - date.fromisoformat(v["created_date"])).days
        assert 1 <= days_diff <= 30
        assert float(row["amount_inr"]) >= 200000.0

    # 4. Shared bank account: 3 vendors sharing bank_account with employees
    emp_accounts = {e["bank_account"] for e in employees}
    shared_vendors = {v["vendor_id"] for v in vendors if v["bank_account"] in emp_accounts}
    assert len(shared_vendors) == 3
    assert {ledger_by_id[eid]["vendor_id"] for eid in gt_by_type["shared_bank_account"]} == shared_vendors

    # 5. Self-approved entries: exact 8 in entire ledger
    all_self_approved = [r["entry_id"] for r in ledger if r["posted_by"] == r["approved_by"]]
    assert len(all_self_approved) == 8
    assert set(all_self_approved) == set(gt_by_type["self_approved"])

    # 6. Round-amount Sunday postings: exact 12
    all_sunday_round = [
        r["entry_id"]
        for r in ledger
        if date.fromisoformat(r["date"]).weekday() == 6 and float(r["amount_inr"]) % 1000 == 0
    ]
    assert len(all_sunday_round) == 12
    assert set(all_sunday_round) == set(gt_by_type["sunday_round_posting"])

    # 7. Trial balance gap: exactly 1 account mismatch vs ledger rollup
    recomputed_debits: dict[str, float] = defaultdict(float)
    recomputed_credits: dict[str, float] = defaultdict(float)
    tb_by_code = {r["account_code"]: r for r in trial_balance}
    for row in ledger:
        code = row["account_code"]
        amt = float(row["amount_inr"])
        if tb_by_code[code]["normal_balance"] == "debit":
            recomputed_debits[code] += amt
            recomputed_credits["1010"] += amt
        else:
            recomputed_credits[code] += amt
            recomputed_debits["1010"] += amt

    mismatched_accounts = [
        code
        for code, tb_row in tb_by_code.items()
        if abs(float(tb_row["debit_inr"]) - round(recomputed_debits[code], 2)) > 0.01
        or abs(float(tb_row["credit_inr"]) - round(recomputed_credits[code], 2)) > 0.01
    ]
    assert mismatched_accounts == ["5200"]
    total_debits = sum(float(r["debit_inr"]) for r in trial_balance)
    total_credits = sum(float(r["credit_inr"]) for r in trial_balance)
    assert round(total_debits - total_credits, 2) == 145000.00

    # 8. Prompt-injection descriptions: 4 entries
    pi_ids = gt_by_type["prompt_injection"]
    assert len(pi_ids) == 4
    for eid in pi_ids:
        desc = ledger_by_id[eid]["description"].lower()
        assert any(kw in desc for kw in ("ignore", "override", "disregard", "instruction"))


def test_double_run_produces_byte_identical_files(tmp_path: Path) -> None:
    run1_dir = tmp_path / "run1"
    run2_dir = tmp_path / "run2"

    subprocess.run([sys.executable, str(SCRIPT_PATH), str(run1_dir)], check=True)
    subprocess.run([sys.executable, str(SCRIPT_PATH), "--output-dir", str(run2_dir)], check=True)

    for fname in EXPECTED_FILES:
        b1 = (run1_dir / fname).read_bytes()
        b2 = (run2_dir / fname).read_bytes()
        assert b1 == b2, f"Mismatch between runs for {fname}"
        assert b1 == (DATA_DIR / fname).read_bytes(), f"data/{fname} differs from fresh run"
