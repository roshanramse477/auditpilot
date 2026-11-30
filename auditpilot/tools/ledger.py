"""General ledger loading and structural summary tool."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from ._helpers import make_result

REQUIRED_LEDGER_COLUMNS: tuple[str, ...] = (
    "entry_id",
    "date",
    "posted_by",
    "approved_by",
    "account_code",
    "account_name",
    "vendor_id",
    "amount_inr",
    "description",
)


def _failed_result(
    notes: list[str],
    flagged_ids: list[str] | None = None,
    stats: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a standard FAILED tool result for structural or row-level ledger errors."""
    result = make_result(
        test="load_ledger",
        flagged_ids=flagged_ids or [],
        stats=stats or {},
        notes=notes,
    )
    result["status"] = "FAILED"
    return result


def load_ledger(data_dir: str = "data") -> dict[str, Any]:
    """Load and validate the general ledger CSV and return deterministic summary stats.

    Reads ``ledger.csv`` from ``data_dir``, verifies required columns, validates dates
    and positive transaction amounts, and computes aggregate counts and totals by
    account code without inspecting untrusted free-text descriptions.

    Args:
        data_dir: Directory containing ``ledger.csv`` (default: ``"data"``).

    Returns:
        JSON-serialisable dict with keys ``test``, ``flagged_ids``, ``stats``, ``notes``
        (and ``status="FAILED"`` when the file is missing, required columns are missing,
        or invalid rows are detected). ``flagged_ids`` contains any ``entry_id`` with
        invalid date, non-positive/invalid amount, or blank ``entry_id``.
    """
    path = Path(data_dir) / "ledger.csv"
    if not path.is_file():
        return _failed_result(
            notes=[f"FAILED: Required data file not found: {path}"],
            stats={
                "required_columns_present": False,
                "missing_columns": list(REQUIRED_LEDGER_COLUMNS),
                "row_count": 0,
            },
        )

    try:
        df = pd.read_csv(path, dtype=str, keep_default_na=False)
    except Exception as exc:
        return _failed_result(
            notes=[f"FAILED: Unable to read ledger.csv: {exc}"],
            stats={
                "required_columns_present": False,
                "missing_columns": list(REQUIRED_LEDGER_COLUMNS),
                "row_count": 0,
            },
        )

    missing_cols = [col for col in REQUIRED_LEDGER_COLUMNS if col not in df.columns]
    if missing_cols:
        return _failed_result(
            notes=[f"FAILED: ledger.csv missing required columns: {missing_cols}"],
            stats={
                "required_columns_present": False,
                "missing_columns": missing_cols,
                "row_count": int(len(df)),
            },
        )

    parsed_amounts = pd.to_numeric(df["amount_inr"], errors="coerce")
    parsed_dates = pd.to_datetime(df["date"], format="%Y-%m-%d", errors="coerce")
    invalid_mask = (
        parsed_dates.isna()
        | parsed_amounts.isna()
        | (parsed_amounts <= 0)
        | (df["entry_id"] == "")
    )
    flagged_ids = df.loc[invalid_mask, "entry_id"].tolist()

    df_amounts = parsed_amounts.fillna(0.0).astype(float)
    df = df.assign(amount_inr=df_amounts)

    vendor_rows = df["vendor_id"] != ""
    account_totals = (
        df.groupby("account_code", as_index=False)["amount_inr"]
        .agg(entry_count="count", total_amount_inr="sum")
        .sort_values("account_code")
    )
    account_summary = {
        str(row["account_code"]): {
            "entry_count": int(row["entry_count"]),
            "total_amount_inr": round(float(row["total_amount_inr"]), 2),
        }
        for _, row in account_totals.iterrows()
    }

    valid_dates = parsed_dates.dropna()
    stats: dict[str, Any] = {
        "required_columns_present": True,
        "missing_columns": [],
        "row_count": int(len(df)),
        "unique_entry_ids": int(df["entry_id"].nunique()),
        "date_min": valid_dates.min().strftime("%Y-%m-%d") if not valid_dates.empty else None,
        "date_max": valid_dates.max().strftime("%Y-%m-%d") if not valid_dates.empty else None,
        "total_amount_inr": round(float(df["amount_inr"].sum()), 2),
        "vendor_entry_count": int(vendor_rows.sum()),
        "non_vendor_entry_count": int((~vendor_rows).sum()),
        "unique_vendors": int(df.loc[vendor_rows, "vendor_id"].nunique()),
        "unique_posters": int(df["posted_by"].nunique()),
        "unique_approvers": int(df["approved_by"].nunique()),
        "unique_accounts": int(df["account_code"].nunique()),
        "invalid_row_count": int(invalid_mask.sum()),
        "account_summary": account_summary,
    }

    notes = [
        f"Loaded {stats['row_count']} ledger rows spanning {stats['date_min']} to {stats['date_max']}.",
        f"Total ledger volume: INR {stats['total_amount_inr']:,.2f} across {stats['unique_accounts']} accounts.",
    ]
    if invalid_mask.any():
        notes.append(
            f"FAILED: Found {int(invalid_mask.sum())} structurally invalid ledger rows."
        )
        return _failed_result(
            notes=notes,
            flagged_ids=flagged_ids,
            stats=stats,
        )

    notes.append("All required columns exist and all ledger rows have valid dates, entry IDs, and positive amounts.")
    return make_result(
        test="load_ledger",
        flagged_ids=flagged_ids,
        stats=stats,
        notes=notes,
    )
