"""General ledger loading and structural summary tool."""

from __future__ import annotations

from typing import Any

import pandas as pd

from ._helpers import make_result, read_ledger_df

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


def load_ledger(data_dir: str = "data") -> dict[str, Any]:
    """Load and validate the general ledger CSV and return deterministic summary stats.

    Reads ``ledger.csv`` from ``data_dir``, verifies required columns, validates dates
    and positive transaction amounts, and computes aggregate counts and totals by
    account code without inspecting untrusted free-text descriptions.

    Args:
        data_dir: Directory containing ``ledger.csv`` (default: ``"data"``).

    Returns:
        JSON-serialisable dict with keys ``test``, ``flagged_ids``, ``stats``, ``notes``.
        ``flagged_ids`` contains any ``entry_id`` with invalid date or non-positive amount.
    """
    df = read_ledger_df(data_dir)
    missing_cols = [col for col in REQUIRED_LEDGER_COLUMNS if col not in df.columns]
    if missing_cols:
        raise ValueError(f"ledger.csv missing required columns: {missing_cols}")

    parsed_dates = pd.to_datetime(df["date"], format="%Y-%m-%d", errors="coerce")
    invalid_mask = parsed_dates.isna() | (df["amount_inr"] <= 0) | (df["entry_id"] == "")
    flagged_ids = df.loc[invalid_mask, "entry_id"].tolist()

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
    if flagged_ids:
        notes.append(f"Found {len(flagged_ids)} structurally invalid ledger rows.")
    else:
        notes.append("All ledger rows have valid dates, entry IDs, and positive amounts.")

    return make_result(
        test="load_ledger",
        flagged_ids=flagged_ids,
        stats=stats,
        notes=notes,
    )
