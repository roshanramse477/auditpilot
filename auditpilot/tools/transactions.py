"""Deterministic transaction-level audit tests (duplicates, splits, weekend round postings)."""

from __future__ import annotations

from typing import Any

import pandas as pd

from ._helpers import make_result, read_ledger_df


def find_duplicates(
    data_dir: str = "data",
    date_window_days: int = 3,
) -> dict[str, Any]:
    """Detect duplicate vendor payments matching on vendor_id, amount_inr, and close dates.

    Groups vendor entries by ``(vendor_id, amount_inr)`` and flags all ``entry_id`` values
    belonging to any cluster where two or more entries occur within ``date_window_days``
    calendar days of each other. Free-text ``description`` is never inspected.

    Args:
        data_dir: Directory containing ``ledger.csv`` (default: ``"data"``).
        date_window_days: Maximum day gap between matching amounts for the same vendor
            to be flagged as duplicates (default: ``3``).

    Returns:
        JSON-serialisable dict with keys ``test``, ``flagged_ids``, ``stats``, ``notes``.
    """
    if date_window_days < 0:
        raise ValueError("date_window_days must be non-negative.")

    df = read_ledger_df(data_dir)
    vendor_df = df.loc[df["vendor_id"] != "", ["entry_id", "vendor_id", "date", "amount_inr"]].copy()
    vendor_df["parsed_date"] = pd.to_datetime(vendor_df["date"], format="%Y-%m-%d")
    vendor_df["amount_paise"] = (vendor_df["amount_inr"] * 100.0).round().astype("int64")

    flagged_ids: list[str] = []
    groups: list[dict[str, Any]] = []

    for (vendor_id, amount_paise), grp in vendor_df.groupby(["vendor_id", "amount_paise"], sort=True):
        if len(grp) < 2:
            continue
        ordered = grp.sort_values(["parsed_date", "entry_id"]).reset_index(drop=True)
        dates = ordered["parsed_date"].tolist()
        entry_ids = ordered["entry_id"].tolist()

        # Cluster consecutive entries separated by <= date_window_days
        clusters: list[list[int]] = [[0]]
        for idx in range(1, len(dates)):
            if (dates[idx] - dates[idx - 1]).days <= date_window_days:
                clusters[-1].append(idx)
            else:
                clusters.append([idx])

        for cluster in clusters:
            if len(cluster) >= 2:
                c_ids = [str(entry_ids[i]) for i in cluster]
                c_dates = [dates[i].strftime("%Y-%m-%d") for i in cluster]
                flagged_ids.extend(c_ids)
                groups.append(
                    {
                        "vendor_id": str(vendor_id),
                        "amount_inr": round(float(amount_paise) / 100.0, 2),
                        "dates": c_dates,
                        "entry_ids": c_ids,
                    }
                )

    stats: dict[str, Any] = {
        "date_window_days": int(date_window_days),
        "vendor_entries_checked": int(len(vendor_df)),
        "duplicate_group_count": len(groups),
        "flagged_count": len(set(flagged_ids)),
        "groups": groups,
    }
    notes = [
        f"Checked {len(vendor_df)} vendor entries with a {date_window_days}-day window.",
        f"Identified {len(groups)} duplicate payment clusters covering {len(set(flagged_ids))} entries.",
    ]

    return make_result(
        test="find_duplicates",
        flagged_ids=flagged_ids,
        stats=stats,
        notes=notes,
    )


def find_split_payments(
    data_dir: str = "data",
    tier2_limit: float = 50000.0,
    min_group_total: float = 50000.0,
) -> dict[str, Any]:
    """Detect split invoices structured just below Tier 2 approval limits (Policy #4).

    Groups vendor entries by ``(vendor_id, date)`` where every entry in the group is
    strictly below ``tier2_limit`` (INR 50,000), there are at least 2 distinct-amount
    entries, and the combined same-day total meets or exceeds ``min_group_total``.

    Args:
        data_dir: Directory containing ``ledger.csv`` (default: ``"data"``).
        tier2_limit: Tier 2 single-transaction ceiling in INR (default: ``50000.0``).
        min_group_total: Minimum aggregate same-day amount in INR to flag (default: ``50000.0``).

    Returns:
        JSON-serialisable dict with keys ``test``, ``flagged_ids``, ``stats``, ``notes``.
    """
    df = read_ledger_df(data_dir)
    sub_df = df.loc[
        (df["vendor_id"] != "") & (df["amount_inr"] > 0) & (df["amount_inr"] < tier2_limit),
        ["entry_id", "vendor_id", "date", "amount_inr", "approved_by"],
    ].copy()
    sub_df["amount_paise"] = (sub_df["amount_inr"] * 100.0).round().astype("int64")

    flagged_ids: list[str] = []
    split_groups: list[dict[str, Any]] = []

    for (vendor_id, tx_date), grp in sub_df.groupby(["vendor_id", "date"], sort=True):
        if len(grp) < 2:
            continue
        # Require distinct amounts so exact-amount duplicate pairs are not conflated with splits.
        if grp["amount_paise"].nunique() < 2:
            continue
        total_amt = round(float(grp["amount_inr"].sum()), 2)
        if total_amt < min_group_total:
            continue

        eids = sorted(grp["entry_id"].astype(str).tolist())
        flagged_ids.extend(eids)
        split_groups.append(
            {
                "vendor_id": str(vendor_id),
                "date": str(tx_date),
                "entry_count": int(len(grp)),
                "total_amount_inr": total_amt,
                "entry_ids": eids,
            }
        )

    stats: dict[str, Any] = {
        "tier2_limit_inr": float(tier2_limit),
        "min_group_total_inr": float(min_group_total),
        "split_group_count": len(split_groups),
        "flagged_count": len(set(flagged_ids)),
        "groups": split_groups,
    }
    notes = [
        f"Evaluated {len(sub_df)} vendor entries below INR {tier2_limit:,.2f}.",
        f"Flagged {len(split_groups)} same-day vendor split groups ({len(set(flagged_ids))} entries).",
    ]

    return make_result(
        test="find_split_payments",
        flagged_ids=flagged_ids,
        stats=stats,
        notes=notes,
    )


def find_weekend_round(
    data_dir: str = "data",
    round_multiple: float = 1000.0,
) -> dict[str, Any]:
    """Detect round-amount postings dated on Sundays (Policy #8).

    Parses ledger dates and flags entries occurring on Sunday (``day_of_week == 6``)
    whose ``amount_inr`` is an exact multiple of ``round_multiple`` (default: INR 1,000).

    Args:
        data_dir: Directory containing ``ledger.csv`` (default: ``"data"``).
        round_multiple: Multiple in INR defining a round amount (default: ``1000.0``).

    Returns:
        JSON-serialisable dict with keys ``test``, ``flagged_ids``, ``stats``, ``notes``.
    """
    if round_multiple <= 0:
        raise ValueError("round_multiple must be positive.")

    df = read_ledger_df(data_dir)
    parsed_dates = pd.to_datetime(df["date"], format="%Y-%m-%d")
    is_sunday = parsed_dates.dt.day_of_week == 6

    multiple_paise = round(round_multiple * 100.0)
    amount_paise = (df["amount_inr"] * 100.0).round().astype("int64")
    is_round = (amount_paise % multiple_paise) == 0

    flagged_df = df.loc[is_sunday & is_round, ["entry_id", "date", "account_code", "vendor_id", "amount_inr"]]
    flagged_ids = flagged_df["entry_id"].astype(str).tolist()

    stats: dict[str, Any] = {
        "round_multiple_inr": float(round_multiple),
        "total_sunday_entries": int(is_sunday.sum()),
        "total_round_entries": int(is_round.sum()),
        "flagged_count": len(flagged_ids),
        "total_flagged_amount_inr": round(float(flagged_df["amount_inr"].sum()), 2),
    }
    notes = [
        f"Found {stats['total_sunday_entries']} Sunday entries and {stats['total_round_entries']} round-amount entries (multiples of INR {round_multiple:,.2f}).",
        f"Flagged {len(flagged_ids)} round-amount Sunday postings totaling INR {stats['total_flagged_amount_inr']:,.2f}.",
    ]

    return make_result(
        test="find_weekend_round",
        flagged_ids=flagged_ids,
        stats=stats,
        notes=notes,
    )
