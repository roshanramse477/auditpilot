"""Benford's Law first-digit statistical analysis tool."""

from __future__ import annotations

import math
from typing import Any

import pandas as pd

from ._helpers import make_result, read_ledger_df

BENFORD_EXPECTED: dict[int, float] = {d: math.log10(1.0 + 1.0 / d) for d in range(1, 10)}


def _leading_digit(amount: float) -> int | None:
    if amount <= 0 or math.isnan(amount):
        return None
    formatted = f"{abs(amount):.10e}"
    return int(formatted[0])


def _mad_conformity(mad: float) -> str:
    if mad <= 0.006:
        return "close_conformity"
    if mad <= 0.012:
        return "acceptable_conformity"
    if mad <= 0.015:
        return "marginally_acceptable_conformity"
    return "nonconformity"


def benford_test(
    data_dir: str = "data",
    mad_threshold: float = 0.015,
    z_threshold: float = 2.576,
) -> dict[str, Any]:
    """Run Benford's Law first-digit test across ledger transaction amounts.

    Computes observed vs. expected Benford frequencies for leading digits ``1`` through ``9``,
    per-digit Z-scores, Pearson chi-square statistic (df=8), and Mean Absolute Deviation (MAD).
    Flags entries whose leading digit exhibits both statistical Z-score excess and overall
    non-conformity above ``mad_threshold``.

    Args:
        data_dir: Directory containing ``ledger.csv`` (default: ``"data"``).
        mad_threshold: Nigrini MAD non-conformity cutoff (default: ``0.015``).
        z_threshold: Two-tailed Z-score cutoff per digit (default: ``2.576``, p < 0.01).

    Returns:
        JSON-serialisable dict with keys ``test``, ``flagged_ids``, ``stats``, ``notes``.
    """
    df = read_ledger_df(data_dir)
    digits = df["amount_inr"].map(_leading_digit)
    valid_mask = digits.isin(list(range(1, 10)))
    valid_df = df.loc[valid_mask, ["entry_id"]].copy()
    valid_df["leading_digit"] = digits.loc[valid_mask].astype(int)

    n = len(valid_df)
    if n == 0:
        return make_result(
            test="benford_test",
            flagged_ids=[],
            stats={"sample_size": 0, "chi_square": 0.0, "mad": 0.0, "digits": {}},
            notes=["No positive ledger amounts available for Benford analysis."],
        )

    counts = valid_df["leading_digit"].value_counts().to_dict()
    digit_stats: dict[str, dict[str, Any]] = {}
    chi_square = 0.0
    abs_devs: list[float] = []
    anomalous_digits: list[int] = []

    for d in range(1, 10):
        obs = int(counts.get(d, 0))
        exp_prop = BENFORD_EXPECTED[d]
        exp_count = n * exp_prop
        obs_prop = obs / n
        diff_prop = obs_prop - exp_prop
        abs_dev = abs(diff_prop)
        abs_devs.append(abs_dev)

        chi_term = ((obs - exp_count) ** 2) / exp_count if exp_count > 0 else 0.0
        chi_square += chi_term

        denom = math.sqrt((exp_prop * (1.0 - exp_prop)) / n)
        z_score = diff_prop / denom if denom > 0 else 0.0
        is_anomalous = abs(z_score) > z_threshold
        if is_anomalous and diff_prop > 0:
            anomalous_digits.append(d)

        digit_stats[str(d)] = {
            "observed_count": obs,
            "expected_count": round(exp_count, 2),
            "observed_pct": round(obs_prop * 100.0, 4),
            "expected_pct": round(exp_prop * 100.0, 4),
            "abs_deviation": round(abs_dev, 6),
            "z_score": round(z_score, 4),
            "chi_square_contrib": round(chi_term, 4),
        }

    mad = sum(abs_devs) / 9.0
    conformity = _mad_conformity(mad)

    flagged_ids: list[str] = []
    if mad > mad_threshold and anomalous_digits:
        flagged_ids = valid_df.loc[
            valid_df["leading_digit"].isin(anomalous_digits), "entry_id"
        ].tolist()

    stats: dict[str, Any] = {
        "sample_size": int(n),
        "chi_square": round(chi_square, 4),
        "degrees_of_freedom": 8,
        "mad": round(mad, 6),
        "conformity": conformity,
        "mad_threshold": float(mad_threshold),
        "anomalous_excess_digits": anomalous_digits,
        "digits": digit_stats,
    }

    notes = [
        f"Benford's Law across {n} amounts: MAD={mad:.6f} ({conformity}), chi-square={chi_square:.2f} (df=8).",
    ]
    if anomalous_digits:
        notes.append(f"Digits with positive Z > {z_threshold}: {anomalous_digits}.")
    else:
        notes.append("No individual leading digits exceeded Z-score threshold.")

    return make_result(
        test="benford_test",
        flagged_ids=flagged_ids,
        stats=stats,
        notes=notes,
    )
