"""End-to-end evaluation: run the full LLM pipeline N times and score it against
data/ground_truth.csv. The agents never see ground_truth.csv, only this script does."""
import asyncio
import json
import sys
import time
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / "auditpilot" / ".env")

from google.adk.runners import InMemoryRunner  # noqa: E402
from google.genai import types

from auditpilot.agent import root_agent
from auditpilot.tools.memo import MEMO_PATH, check_memo_numbers, memo_corpus

RUNS = int(sys.argv[1]) if len(sys.argv) > 1 else 3
PAUSE_SECONDS = 60  # breathing room between runs for free-tier quota
APP, USER = "auditpilot", "eval"

gt = pd.read_csv("data/ground_truth.csv")
gt["entry_id"] = gt["entry_id"].astype(str)
ALL_TRUTH = set(gt["entry_id"])


async def one_run() -> dict:
    runner = InMemoryRunner(agent=root_agent, app_name=APP)
    session = await runner.session_service.create_session(app_name=APP, user_id=USER)
    msg = types.Content(role="user", parts=[types.Part(text="start audit")])
    async for _ in runner.run_async(user_id=USER, session_id=session.id, new_message=msg):
        pass
    final = await runner.session_service.get_session(
        app_name=APP, user_id=USER, session_id=session.id
    )
    return dict(final.state)


def score(state: dict) -> dict:
    findings = state.get("ranked_findings") or []
    kept = [f for f in findings if f.get("status") != "dropped"]
    reported = {str(e) for f in kept for e in f.get("entry_ids", [])}
    per_type = {}
    for atype, grp in gt.groupby("anomaly_type"):
        truth = set(grp["entry_id"])
        per_type[atype] = len(truth & reported) / len(truth)
    precision = len(reported & ALL_TRUTH) / len(reported) if reported else float("nan")
    memo_check = None
    if Path(MEMO_PATH).exists():
        memo = Path(MEMO_PATH).read_text()
        memo_check = check_memo_numbers(memo, memo_corpus(state))
    return {
        "findings": len(findings),
        "kept": len(kept),
        "reported_ids": len(reported),
        "precision": precision,
        "recall": per_type,
        "memo_check": memo_check,
    }


def main() -> None:
    results = []
    for i in range(1, RUNS + 1):
        print(f"--- run {i}/{RUNS} ---", flush=True)
        try:
            state = asyncio.run(one_run())
            r = score(state)
            r["ok"] = True
        except Exception as exc:  # keep going, report failures honestly
            r = {"ok": False, "error": f"{type(exc).__name__}: {str(exc)[:200]}"}
        print(json.dumps(r, default=str)[:600], flush=True)
        results.append(r)
        if i < RUNS:
            time.sleep(PAUSE_SECONDS)

    ok = [r for r in results if r["ok"]]
    lines = [
        "# End-to-end evaluation (full LLM pipeline, synthetic data)",
        "",
        f"Runs attempted: {RUNS}, completed: {len(ok)}",
        "",
    ]
    if ok:
        types_ = sorted(gt["anomaly_type"].unique())
        lines += ["| anomaly | " + " | ".join(f"run {i+1}" for i in range(len(ok))) + " | mean |",
                  "|---|" + "---|" * (len(ok) + 1)]
        for t in types_:
            vals = [r["recall"][t] for r in ok]
            lines.append(f"| {t} | " + " | ".join(f"{v:.0%}" for v in vals) + f" | {sum(vals)/len(vals):.0%} |")
        precs = [r["precision"] for r in ok]
        lines += ["", "Entry-level precision per run: " + ", ".join(f"{p:.0%}" for p in precs),
                  "(duplicate pairs flag both entries, so entry-level precision understates pair-level precision)"]
        lines += ["", "Memo number check per run: " + "; ".join(str(r["memo_check"]) for r in ok)]
    for i, r in enumerate(results, 1):
        if not r["ok"]:
            lines.append(f"\nRun {i} failed: {r['error']}")
    Path("evals/results_e2e.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
