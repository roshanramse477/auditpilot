import pandas as pd
from google.adk.agents import LlmAgent

import auditpilot.callbacks as c
from auditpilot.agent import root_agent


def test_bank_accounts_are_masked():
    acct = str(pd.read_csv("data/vendors.csv")["bank_account"].dropna().iloc[0])
    out = c.mask_text(f"Pay vendor account {acct} today")
    assert acct not in out


def test_callbacks_attached_to_every_llm_agent():
    agents = [a for a in c.iter_agents(root_agent) if isinstance(a, LlmAgent)]
    assert agents
    for a in agents:
        assert a.before_tool_callback and a.after_tool_callback, a.name
        assert a.before_model_callback and a.after_model_callback, a.name
