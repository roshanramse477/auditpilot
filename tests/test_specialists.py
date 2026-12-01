from types import SimpleNamespace

from google.adk.agents import SequentialAgent

from auditpilot.agents.specialists import _skip_if_intake_failed, specialists
from auditpilot.tools import (
    benford_test, find_duplicates, find_ghost_vendors, find_split_payments,
    find_weekend_round, ratio_table, vendor_bank_overlap,
)
from auditpilot.tools.suspicious_text import scan_suspicious_text


def _tool_names(agent):
    return sorted(fn.__name__ for fn in agent.tools)


def test_specialists_configuration():
    assert isinstance(specialists, SequentialAgent)
    by_name = {a.name: a for a in specialists.sub_agents}
    assert set(by_name) == {"anomaly_agent", "vendor_agent", "ratio_agent"}

    keys = [a.output_key for a in specialists.sub_agents]
    assert sorted(keys) == ["anomaly_findings", "ratio_findings", "vendor_findings"]
    assert len(set(keys)) == 3

    assert _tool_names(by_name["anomaly_agent"]) == sorted(
        f.__name__ for f in [benford_test, find_duplicates, find_split_payments, find_weekend_round, scan_suspicious_text]
    )
    assert _tool_names(by_name["vendor_agent"]) == sorted(
        f.__name__ for f in [vendor_bank_overlap, find_ghost_vendors]
    )
    assert _tool_names(by_name["ratio_agent"]) == [ratio_table.__name__]

    for agent in specialists.sub_agents:
        assert "untrusted data" in str(agent.instruction).lower()


def test_specialists_skipped_when_intake_failed():
    ctx = SimpleNamespace(state={"data_profile": "**Validation Status**: `FAILED`"})
    assert _skip_if_intake_failed(ctx) is not None


def test_specialists_run_when_intake_passed():
    ctx = SimpleNamespace(state={"data_profile": "**Validation Status**: `PASSED`"})
    assert _skip_if_intake_failed(ctx) is None
