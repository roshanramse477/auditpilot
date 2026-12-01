import json
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest
from pydantic import ValidationError

from auditpilot.agents.risk import _rank_after_agent, risk_agent
from auditpilot.schemas import Finding, ProposedFindings
from auditpilot.tools.risk import calculate_amount_at_risk, rank_findings, risk_band

DATA = str(Path(__file__).resolve().parents[1] / "data")
LEDGER = pd.read_csv(Path(DATA) / "ledger.csv")
IDS = LEDGER["entry_id"].head(2).tolist()
AMOUNT = float(LEDGER["amount_inr"].head(2).sum())


def _p(fid="F-001", ids=None, likelihood=4, impact=5, **extra):
    base = {"id": fid, "category": "x", "title": "t", "entry_ids": IDS if ids is None else ids,
            "evidence": ["tool: stat"], "likelihood": likelihood, "impact": impact, "rationale": "r"}
    base.update(extra)
    return base


def test_schema_rejects_bad_values():
    good = dict(id="F", category="c", title="t", entry_ids=["ENT-0001"], evidence=[], amount_at_risk_inr=0,
                likelihood=3, impact=3, score=9, risk_band="medium", rationale="r")
    Finding(**good)
    with pytest.raises(ValidationError):
        Finding(**{**good, "likelihood": 6})
    with pytest.raises(ValidationError):
        Finding(**{**good, "entry_ids": []})


def test_score_and_amount_are_computed_by_code_not_model():
    result = rank_findings({"findings": [_p(amount_at_risk_inr=1, score=1)]}, DATA)
    f = result["ranked"][0]
    assert f["score"] == 20
    assert f["risk_band"] == "high"
    assert f["amount_at_risk_inr"] == pytest.approx(AMOUNT)
    assert f["status"] == "open"


def test_ranked_sorted_by_score_and_every_finding_has_entry_id():
    proposed = [_p("A", likelihood=2, impact=2), _p("B", likelihood=5, impact=5), _p("C", likelihood=3, impact=4)]
    ranked = rank_findings(proposed, DATA)["ranked"]
    scores = [f["score"] for f in ranked]
    assert scores == sorted(scores, reverse=True) == [25, 12, 4]
    assert all(len(f["entry_ids"]) >= 1 for f in ranked)


def test_findings_without_entry_ids_or_bad_scores_are_rejected_with_reason():
    result = rank_findings([_p("A", ids=[]), _p("B", likelihood=9), _p("C")], DATA)
    assert [f["id"] for f in result["ranked"]] == ["C"]
    assert len(result["rejected"]) == 2
    assert all(r["reason"] for r in result["rejected"])


def test_accepts_json_string_pydantic_and_dict_inputs():
    payload = {"findings": [_p()]}
    assert len(rank_findings(json.dumps(payload), DATA)["ranked"]) == 1
    assert len(rank_findings("```json\n" + json.dumps(payload) + "\n```", DATA)["ranked"]) == 1
    assert len(rank_findings(ProposedFindings(**payload), DATA)["ranked"]) == 1
    assert rank_findings(None, DATA) == {"ranked": [], "rejected": []}
    assert rank_findings("not json", DATA) == {"ranked": [], "rejected": []}


def test_risk_band_boundaries():
    assert [risk_band(s) for s in (1, 6, 8, 12, 15, 25)] == ["low", "low", "medium", "medium", "high", "high"]


def test_amount_at_risk_counts_each_entry_once_and_ignores_non_ledger_ids():
    r = calculate_amount_at_risk(IDS + IDS + ["TB-5200"], DATA)
    assert r["stats"]["amount_at_risk_inr"] == pytest.approx(AMOUNT)
    assert r["stats"]["ignored_ids"] == ["TB-5200"]


def test_risk_agent_configuration():
    assert risk_agent.name == "risk_agent"
    assert risk_agent.output_key == "proposed_findings"
    assert risk_agent.output_schema is ProposedFindings
    assert not risk_agent.tools
    assert risk_agent.after_agent_callback is not None
    assert "do not compute" in str(risk_agent.instruction).lower()


def test_callback_writes_ranked_findings_to_state():
    ctx = SimpleNamespace(state={"proposed_findings": {"findings": [_p("A", likelihood=1, impact=2), _p("B")]}})
    _rank_after_agent(ctx)
    assert [f["id"] for f in ctx.state["ranked_findings"]] == ["B", "A"]
    assert ctx.state["rejected_findings"] == []
