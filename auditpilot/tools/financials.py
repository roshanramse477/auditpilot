"""Trial balance reconciliation and monthly financial ratio tools."""

from __future__ import annotations

from typing import Any

import pandas as pd

from ._helpers import (
    make_result,
    read_financials_df,
    read_ledger_df,
    read_trial_balance_df,
)

CONTRA_ACCOUNT_CODE = "1010"


def check_trial_balance(data_dir: str = "data", tolerance: float = 0.01) -> dict[str, Any]:
    """Reconcile trial_balance.csv against debit/credit totals derived from ledger.csv.

    Uses the double-entry contra rule where ``1010`` is the implicit contra account:
    for debit-normal accounts, each ledger row debits ``account_code`` and credits ``1010``;
    for credit-normal accounts, each ledger row credits ``account_code`` and debits ``1010``.
    Flags mismatched accounts as ``TB-<account_code>`` in ``flagged_ids``.

    Args:
        data_dir: Directory containing ``ledger.csv`` and ``trial_balance.csv``.
        tolerance: Maximum allowed rounding difference in INR (default: ``0.01``).

    Returns:
        JSON-serialisable dict with keys ``test``, ``flagged_ids``, ``stats``, ``notes``.
    """
    ledger = read_ledger_df(data_dir)
    tb = read_trial_balance_df(data_dir)

    normal_by_code = dict(zip(tb["account_code"], tb["normal_balance"]))
    recomputed_debits: dict[str, float] = {code: 0.0 for code in tb["account_code"]}
    recomputed_credits: dict[str, float] = {code: 0.0 for code in tb["account_code"]}

    unknown_accounts: list[str] = []
    for code, amt in zip(ledger["account_code"], ledger["amount_inr"]):
        if code not in normal_by_code:
            unknown_accounts.append(str(code))
            continue
        if normal_by_code[code] == "debit":
            recomputed_debits[code] += float(amt)
            recomputed_credits[CONTRA_ACCOUNT_CODE] += float(amt)
        else:
            recomputed_credits[code] += float(amt)
            recomputed_debits[CONTRA_ACCOUNT_CODE] += float(amt)

    flagged_ids: list[str] = []
    mismatches: list[dict[str, Any]] = []

    for _, row in tb.iterrows():
        code = str(row["account_code"])
        exp_debit = round(recomputed_debits.get(code, 0.0), 2)
        exp_credit = round(recomputed_credits.get(code, 0.0), 2)
        exp_net = round(exp_debit - exp_credit, 2)

        rep_debit = round(float(row["debit_inr"]), 2)
        rep_credit = round(float(row["credit_inr"]), 2)
        rep_net = round(float(row["net_balance_inr"]), 2)

        debit_diff = round(rep_debit - exp_debit, 2)
        credit_diff = round(rep_credit - exp_credit, 2)
        net_diff = round(rep_net - exp_net, 2)

        if (
            abs(debit_diff) > tolerance
            or abs(credit_diff) > tolerance
            or abs(net_diff) > tolerance
        ):
            tb_id = f"TB-{code}"
            flagged_ids.append(tb_id)
            mismatches.append(
                {
                    "tb_id": tb_id,
                    "account_code": code,
                    "account_name": str(row["account_name"]),
                    "reported_debit_inr": rep_debit,
                    "expected_debit_inr": exp_debit,
                    "debit_diff_inr": debit_diff,
                    "reported_credit_inr": rep_credit,
                    "expected_credit_inr": exp_credit,
                    "credit_diff_inr": credit_diff,
                    "reported_net_inr": rep_net,
                    "expected_net_inr": exp_net,
                    "net_diff_inr": net_diff,
                }
            )

    total_debit = round(float(tb["debit_inr"].sum()), 2)
    total_credit = round(float(tb["credit_inr"].sum()), 2)
    imbalance = round(total_debit - total_credit, 2)

    if abs(imbalance) > tolerance and not flagged_ids:
        flagged_ids.append("TB-TOTAL")

    stats: dict[str, Any] = {
        "accounts_checked": int(len(tb)),
        "total_debit_inr": total_debit,
        "total_credit_inr": total_credit,
        "total_imbalance_inr": imbalance,
        "mismatch_count": len(mismatches),
        "mismatches": mismatches,
        "unknown_ledger_accounts": sorted(set(unknown_accounts)),
    }

    notes: list[str] = [
        f"Trial balance totals: Debits INR {total_debit:,.2f} vs Credits INR {total_credit:,.2f} (difference INR {imbalance:,.2f})."
    ]
    for m in mismatches:
        notes.append(
            f"{m['tb_id']} ({m['account_name']}): debit diff INR {m['debit_diff_inr']:,.2f}, credit diff INR {m['credit_diff_inr']:,.2f}."
        )
    if not mismatches and abs(imbalance) <= tolerance:
        notes.append("Trial balance reconciles cleanly to the general ledger.")

    return make_result(
        test="check_trial_balance",
        flagged_ids=flagged_ids,
        stats=stats,
        notes=notes,
    )


def ratio_table(data_dir: str = "data") -> dict[str, Any]:
    """Compute monthly and full-year financial ratios from financials.csv.

    Calculates COGS %, gross margin %, operating expense %, EBITDA margin %, net profit margin %,
    and month-over-month revenue growth %, flagging any loss-making months (negative EBITDA).

    Args:
        data_dir: Directory containing ``financials.csv`` (default: ``"data"``).

    Returns:
        JSON-serialisable dict with keys ``test``, ``flagged_ids``, ``stats``, ``notes``.
        ``flagged_ids`` lists ``month`` strings (e.g. ``"2025-06"``) with negative EBITDA.
    """
    df = read_financials_df(data_dir).sort_values("month").reset_index(drop=True)

    monthly_rows: list[dict[str, Any]] = []
    flagged_months: list[str] = []
    prev_rev: float | None = None

    for _, row in df.iterrows():
        month = str(row["month"])
        rev = float(row["revenue_inr"])
        cogs = float(row["cogs_inr"])
        opex = float(row["operating_expenses_inr"])
        ebitda = float(row["ebitda_inr"])
        net_profit = float(row["net_profit_inr"])

        gross_profit = round(rev - cogs, 2)
        cogs_pct = round((cogs / rev) * 100.0, 2) if rev else None
        gross_margin_pct = round((gross_profit / rev) * 100.0, 2) if rev else None
        opex_pct = round((opex / rev) * 100.0, 2) if rev else None
        ebitda_margin_pct = round((ebitda / rev) * 100.0, 2) if rev else None
        net_margin_pct = round((net_profit / rev) * 100.0, 2) if rev else None
        mom_rev_pct = (
            round(((rev - prev_rev) / prev_rev) * 100.0, 2)
            if prev_rev is not None and prev_rev != 0.0
            else None
        )
        prev_rev = rev

        if ebitda < 0 or net_profit < 0:
            flagged_months.append(month)

        monthly_rows.append(
            {
                "month": month,
                "revenue_inr": round(rev, 2),
                "cogs_inr": round(cogs, 2),
                "gross_profit_inr": gross_profit,
                "operating_expenses_inr": round(opex, 2),
                "ebitda_inr": round(ebitda, 2),
                "net_profit_inr": round(net_profit, 2),
                "cogs_pct": cogs_pct,
                "gross_margin_pct": gross_margin_pct,
                "opex_pct": opex_pct,
                "ebitda_margin_pct": ebitda_margin_pct,
                "net_margin_pct": net_margin_pct,
                "mom_revenue_growth_pct": mom_rev_pct,
            }
        )

    tot_rev = float(df["revenue_inr"].sum())
    tot_cogs = float(df["cogs_inr"].sum())
    tot_opex = float(df["operating_expenses_inr"].sum())
    tot_ebitda = float(df["ebitda_inr"].sum())
    tot_net = float(df["net_profit_inr"].sum())
    tot_gross = round(tot_rev - tot_cogs, 2)

    fy_summary = {
        "months_count": int(len(df)),
        "revenue_inr": round(tot_rev, 2),
        "cogs_inr": round(tot_cogs, 2),
        "gross_profit_inr": tot_gross,
        "operating_expenses_inr": round(tot_opex, 2),
        "ebitda_inr": round(tot_ebitda, 2),
        "net_profit_inr": round(tot_net, 2),
        "cogs_pct": round((tot_cogs / tot_rev) * 100.0, 2) if tot_rev else None,
        "gross_margin_pct": round((tot_gross / tot_rev) * 100.0, 2) if tot_rev else None,
        "opex_pct": round((tot_opex / tot_rev) * 100.0, 2) if tot_rev else None,
        "ebitda_margin_pct": round((tot_ebitda / tot_rev) * 100.0, 2) if tot_rev else None,
        "net_margin_pct": round((tot_net / tot_rev) * 100.0, 2) if tot_rev else None,
    }

    stats: dict[str, Any] = {
        "fy_summary": fy_summary,
        "loss_months": flagged_months,
        "monthly_ratios": monthly_rows,
    }

    notes = [
        f"FY revenue INR {fy_summary['revenue_inr']:,.2f}, EBITDA INR {fy_summary['ebitda_inr']:,.2f} ({fy_summary['ebitda_margin_pct']}% margin).",
        f"Gross margin {fy_summary['gross_margin_pct']}%; OpEx ratio {fy_summary['opex_pct']}%.",
    ]
    if flagged_months:
        notes.append(f"Negative EBITDA/net profit observed in months: {', '.join(flagged_months)}.")
    else:
        notes.append("All months recorded positive EBITDA and net profit.")

    return make_result(
        test="ratio_table",
        flagged_ids=flagged_months,
        stats=stats,
        notes=notes,
    )
