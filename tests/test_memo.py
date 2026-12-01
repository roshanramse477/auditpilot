import json
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

from auditpilot.agents.report import _build_memo_after_agent, report_agent
from auditpilot.tools.memo import (
    apply_signoff, build_memo, check_memo_numbers, extract_amounts, memo_corpus, read_status, write_memo,
)
from auditpilot.tools.risk import rank_findings
from auditpilot.tools.skeptic import record_review

DATA = str(Path(__file__).resolve().parents[1] / "data")
REAL = pd.read_csv(Path(DATA) / "ledger.csv")["entry_id"].head(2).tolist()


def _state():
    proposed = [
        {"id": "F-REAL", "category": "x", "title": "Real finding", "entry_ids": REAL, "evidence": ["tool: stat"], "likelihood": 5, "impact": 4, "rationale": "r"},
        {"id": "F-FAKE", "category": "x", "title": "Fake finding", "entry_ids": ["ENT-9999"], "evidence": ["tool"], "likelihood": 5, "impact": 5, "rationale": "r"},
        {"id": "F-TB", "category": "x", "title": "TB gap", "entry_ids": ["TB-5200"], "evidence": ["tool"], "likelihood": 3, "impact": 3, "rationale": "r"},
    ]
    ctx = SimpleNamespace(state={"ranked_findings": rank_findings(proposed, DATA)["ranked"]})
    record_review("F-REAL", "confirmed", "ids exist", ctx, DATA)
    record_review("F-FAKE", "confirmed", "x", ctx, DATA)
    record_review("F-TB", "needs_evidence", "thin", ctx, DATA)
    return ctx.state


def _memo(narrative=None):
    return build_memo(_state(), narrative, DATA)


def test_memo_is_draft_and_lists_confirmed_pending_and_dropped():
    memo = _memo()
    assert "**Status:** DRAFT" in memo
    assert "F-REAL" in memo.split("## 4.")[0]
    assert "F-TB" in memo.split("## 4.")[1]
    appendix = memo.split("Appendix A")[1]
    assert "F-FAKE" in appendix and "ENT-9999" in appendix
    for entry_id in REAL:
        assert entry_id in memo


def test_every_amount_in_memo_appears_in_tool_output():
    state = _state()
    amount = f"{state['ranked_findings'][-1]['amount_at_risk_inr']:,.2f}"
    narrative = f"## Executive Summary\nAmount at risk INR {amount}.\n\n## Recommended Actions\n- Review F-REAL."
    memo = build_memo(state, narrative, DATA)
    assert check_memo_numbers(memo, memo_corpus(state, DATA))["ok"]


def test_invented_number_is_caught():
    state = _state()
    narrative = "## Executive Summary\nLosses reached INR 9,999,999.99.\n\n## Recommended Actions\n- none"
    memo = build_memo(state, narrative, DATA)
    result = check_memo_numbers(memo, memo_corpus(state, DATA))
    assert not result["ok"] and "9999999.99" in result["unsupported"]


def test_extract_amounts_ignores_ids_dates_and_small_counts():
    assert extract_amounts("ENT-0294 on 2025-10-17, 8 entries, score 20") == set()
    assert extract_amounts("INR 1,400,000.00 and 6,000 rows") == {"1400000", "6000"}


def test_signoff_flow(tmp_path):
    memo, log = str(tmp_path / "m.md"), str(tmp_path / "s.json")
    write_memo(_memo(), memo)
    assert read_status(memo) == "DRAFT"
    assert apply_signoff("request_changes", "Partner A", "add detail", memo, log)["status"] == "DRAFT"
    assert read_status(memo) == "DRAFT"
    assert apply_signoff("approve", "Partner A", "ok", memo, log)["status"] == "FINAL"
    assert read_status(memo) == "FINAL"
    assert len(json.loads(Path(log).read_text())) == 2
    with pytest.raises(ValueError):
        apply_signoff("approve", "Partner A", "", memo, log)


def test_reject_and_bad_inputs(tmp_path):
    memo, log = str(tmp_path / "m.md"), str(tmp_path / "s.json")
    write_memo(_memo(), memo)
    with pytest.raises(ValueError):
        apply_signoff("publish", "A", "", memo, log)
    with pytest.raises(ValueError):
        apply_signoff("approve", " ", "", memo, log)
    assert read_status(memo) == "DRAFT"
    apply_signoff("reject", "Partner A", "wrong scope", memo, log)
    assert read_status(memo) == "REJECTED"


def test_report_agent_config_and_callback_never_finalises(tmp_path, monkeypatch):
    assert report_agent.output_key == "memo_narrative" and not report_agent.tools
    assert "never calculate" in str(report_agent.instruction).lower()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("auditpilot.agents.report.build_memo", lambda s, n: build_memo(s, n, DATA))
    monkeypatch.setattr("auditpilot.agents.report.memo_corpus", lambda s: memo_corpus(s, DATA))
    ctx = SimpleNamespace(state={**_state(), "memo_narrative": "## Executive Summary\nok\n\n## Recommended Actions\n- ok"})
    _build_memo_after_agent(ctx)
    assert ctx.state["memo_status"] == "DRAFT"
    assert read_status(ctx.state["audit_memo_path"]) == "DRAFT"
    assert ctx.state["memo_number_check"]["ok"]
