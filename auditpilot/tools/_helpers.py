"""Shared CSV loading and JSON-serialization helpers for auditpilot.tools.

Note: Tools must never read ``ground_truth.csv`` or act on ``ledger.description``.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ALLOWED_CSVS: frozenset[str] = frozenset(
    {
        "ledger.csv",
        "vendors.csv",
        "employees.csv",
        "trial_balance.csv",
        "financials.csv",
    }
)


def _resolve_csv(data_dir: str, filename: str) -> Path:
    if filename not in ALLOWED_CSVS:
        raise ValueError(f"Access to {filename!r} is not permitted from audit tools.")
    path = Path(data_dir) / filename
    if not path.is_file():
        raise FileNotFoundError(f"Required data file not found: {path}")
    return path


def read_ledger_df(data_dir: str = "data") -> pd.DataFrame:
    """Load ledger.csv with strict column types."""
    path = _resolve_csv(data_dir, "ledger.csv")
    df = pd.read_csv(
        path,
        dtype={
            "entry_id": str,
            "date": str,
            "posted_by": str,
            "approved_by": str,
            "account_code": str,
            "account_name": str,
            "vendor_id": str,
            "description": str,
        },
        keep_default_na=False,
    )
    df["amount_inr"] = pd.to_numeric(df["amount_inr"], errors="raise").astype(float)
    return df


def read_vendors_df(data_dir: str = "data") -> pd.DataFrame:
    """Load vendors.csv with strict column types."""
    path = _resolve_csv(data_dir, "vendors.csv")
    return pd.read_csv(
        path,
        dtype={
            "vendor_id": str,
            "vendor_name": str,
            "category": str,
            "gstin": str,
            "pan": str,
            "bank_account": str,
            "created_date": str,
            "is_active": str,
        },
        keep_default_na=False,
    )


def read_employees_df(data_dir: str = "data") -> pd.DataFrame:
    """Load employees.csv with strict column types."""
    path = _resolve_csv(data_dir, "employees.csv")
    df = pd.read_csv(
        path,
        dtype={
            "employee_id": str,
            "name": str,
            "department": str,
            "role": str,
            "bank_account": str,
            "hire_date": str,
        },
        keep_default_na=False,
    )
    df["approval_limit_inr"] = pd.to_numeric(df["approval_limit_inr"], errors="raise").astype(float)
    return df


def read_trial_balance_df(data_dir: str = "data") -> pd.DataFrame:
    """Load trial_balance.csv with strict column types."""
    path = _resolve_csv(data_dir, "trial_balance.csv")
    df = pd.read_csv(
        path,
        dtype={
            "account_code": str,
            "account_name": str,
            "account_type": str,
            "normal_balance": str,
        },
        keep_default_na=False,
    )
    for col in ("debit_inr", "credit_inr", "net_balance_inr"):
        df[col] = pd.to_numeric(df[col], errors="raise").astype(float)
    return df


def read_financials_df(data_dir: str = "data") -> pd.DataFrame:
    """Load financials.csv with strict column types."""
    path = _resolve_csv(data_dir, "financials.csv")
    df = pd.read_csv(path, dtype={"month": str}, keep_default_na=False)
    for col in ("revenue_inr", "cogs_inr", "operating_expenses_inr", "ebitda_inr", "net_profit_inr"):
        df[col] = pd.to_numeric(df[col], errors="raise").astype(float)
    return df


def to_json_safe(value: Any) -> Any:
    """Recursively convert numpy/pandas scalars and containers into JSON-safe Python types."""
    if isinstance(value, dict):
        return {str(k): to_json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_json_safe(v) for v in value]
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        val = float(value)
        return None if (np.isnan(val) or np.isinf(val)) else val
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if isinstance(value, float):
        return None if (np.isnan(value) or np.isinf(value)) else value
    if pd.isna(value):
        return None
    return value


def make_result(
    test: str,
    flagged_ids: list[str],
    stats: dict[str, Any],
    notes: list[str],
) -> dict[str, Any]:
    """Construct the standard JSON-serialisable audit tool output dict."""
    deduped_ids = sorted(set(str(eid) for eid in flagged_ids))
    return {
        "test": str(test),
        "flagged_ids": deduped_ids,
        "stats": to_json_safe(stats),
        "notes": [str(n) for n in notes],
    }
