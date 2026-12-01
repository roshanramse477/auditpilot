# AuditPilot

A multi-agent audit and risk copilot for company finance data, built with Google ADK and Gemini.
It tests 100% of journal entries with deterministic Python tools, lets LLM agents interpret and
prioritise the exceptions, challenges its own findings with a skeptic loop, and drafts an audit
memo that a human signs off.

> All data is **synthetic** (a fictional Indian company, FY 2025-26). This is a learning prototype,
> not an audit methodology. Never use it on real client data.

## Architecture

```
audit_lead (SequentialAgent)
 |- intake_agent        validate data, reconcile trial balance
 |- specialists         anomaly, vendor, ratio, policy agents
 |- risk_agent          likelihood x impact, ranked findings
 |- skeptic_loop        challenge evidence, verify entry IDs (max 3 rounds)
 `- report_agent        DRAFT memo -> human sign-off -> FINAL
```

Rule: **LLMs reason, code calculates.** Every number comes from a pandas tool, and every finding cites entry IDs.

## Guardrails
- Ledger text is treated as untrusted data (4 planted prompt-injection rows, tested)
- Least privilege: each agent only has its own tools
- ADK callbacks write an append-only `audit_trail.jsonl` and mask bank account numbers before they reach the model
- Human sign-off before a memo becomes FINAL
- Gemini calls retry on 429/503 with exponential backoff

## Evaluation
Deterministic tools vs planted anomalies: see `evals/results.md`. Recall is 100% on all 8 anomaly types.
Duplicate-payment precision reads 50% at entry level because the test flags both entries of each pair.
End-to-end (full LLM pipeline, 1 run): 100% recall on all 8 anomaly types, 81% entry-level precision, memo number check passed. Variance over multiple runs is not measured yet (`python -m evals.run_e2e 3`, limited by Gemini free-tier quota).

## How to run
```
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
echo "GOOGLE_API_KEY=your-key" > auditpilot/.env
python scripts/make_data.py
python -m pytest -q
python -m evals.run_eval
adk web --port 8000      # run from the repo root
```

## Limitations
Synthetic data only, free-tier API rate limits (429s), LLM steps are non-deterministic,
and the system supports an auditor, it does not replace one.

## Roadmap
Part 2: containerise and host on AWS with a web sign-off button.
