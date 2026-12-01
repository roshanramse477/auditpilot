from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest
from google.adk.agents import LoopAgent

from auditpilot.agents.skeptic import SettleChecker, skeptic_agent, skeptic_loop
from auditpilot.tools.risk import rank_findings
from auditpilot.tools.skeptic import dropped_appendix, pending_findings, record_review, verify_entry_ids

DATA = str(Path(__file__).resolve().parents[1] / "data")
REAL = pd.read_csv(Path(DATA) / "ledger.csv")["entry_id"].head(2).tolist()


def _state():
    proposed = [
        {"id": "REAL", "category": "x", "title": "real", "entry_ids": REAL, "evidence": ["tool"], "likelihood": 4, "impact": 4, "rationale": "r"},
        {"id": "FAKE", "category": "x", "title": "fake", "entry_ids": ["ENT-9999", REAL[0]], "evidence": ["tool"], "likelihood": 5, "impact": 5, "rationale": "r"},
        {"id": "TB", "category": "x", "title": "tb", "entry_ids": ["TB-5200"], "evidence": ["tool"], "likelihood": 3, "impact": 3, "rationale": "r"},
    ]
    return rank_findings(proposed, DATA)["ranked"]


def _ctx():
    return SimpleNamespace(state={"ranked_findings": _state()})


def _by_id(ctx):
    return {f["id"]: f for f in ctx.state["ranked_findings"]}


def test_verify_entry_ids_flags_only_missing_ledger_ids():
    r = verify_entry_ids(REAL + ["ENT-9999", "TB-5200"], DATA)
    assert r["flagged_ids"] == ["ENT-9999"]
    assert r["stats"]["not_ledger_ids"] == ["TB-5200"]


def test_fake_entry_id_is_dropped_even_if_model_says_confirmed():
    ctx = _ctx()
    out = record_review("FAKE", "confirmed", "looks fine", ctx, DATA)
    f = _by_id(ctx)["FAKE"]
    assert f["status"] == "dropped"
    assert "ENT-9999" in f["review_reason"]
    assert out["stats"]["final_status"] == "dropped"


def test_real_finding_stays_confirmed_and_non_ledger_ids_are_not_auto_dropped():
    ctx = _ctx()
    record_review("REAL", "confirmed", "ids exist and evidence supports it", ctx, DATA)
    record_review("TB", "confirmed", "reconciliation gap reported by tool", ctx, DATA)
    f = _by_id(ctx)
    assert f["REAL"]["status"] == "confirmed"
    assert f["TB"]["status"] == "confirmed"


def test_invalid_status_and_unknown_finding_fail():
    ctx = _ctx()
    assert record_review("REAL", "maybe", "x", ctx, DATA)["status"] == "FAILED"
    assert record_review("NOPE", "confirmed", "x", ctx, DATA)["status"] == "FAILED"


def test_nothing_is_deleted_and_dropped_appendix_keeps_reason():
    ctx = _ctx()
    before = len(ctx.state["ranked_findings"])
    record_review("FAKE", "confirmed", "x", ctx, DATA)
    assert len(ctx.state["ranked_findings"]) == before
    appendix = dropped_appendix(ctx.state["ranked_findings"])
    assert [a["id"] for a in appendix] == ["FAKE"] and appendix[0]["reason"]


def test_pending_findings_drives_loop_end():
    ctx = _ctx()
    assert len(pending_findings(ctx.state["ranked_findings"])) == 3
    record_review("REAL", "confirmed", "ok", ctx, DATA)
    record_review("FAKE", "confirmed", "ok", ctx, DATA)
    record_review("TB", "needs_evidence", "thin", ctx, DATA)
    assert [f["id"] for f in pending_findings(ctx.state["ranked_findings"])] == ["TB"]
    record_review("TB", "confirmed", "ok", ctx, DATA)
    assert pending_findings(ctx.state["ranked_findings"]) == []


def test_loop_configuration():
    assert isinstance(skeptic_loop, LoopAgent)
    assert skeptic_loop.max_iterations == 3
    assert isinstance(skeptic_loop.sub_agents[1], SettleChecker)
    assert skeptic_loop.sub_agents[0] is skeptic_agent
    assert sorted(fn.__name__ for fn in skeptic_agent.tools) == ["record_review", "verify_entry_ids"]
    assert "untrusted data" in str(skeptic_agent.instruction).lower()
