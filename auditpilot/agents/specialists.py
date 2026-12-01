import re

from google.adk.agents import SequentialAgent
from google.genai import types

from auditpilot.agents.anomaly import anomaly_agent
from auditpilot.agents.policy import policy_agent
from auditpilot.agents.ratio import ratio_agent
from auditpilot.agents.vendor import vendor_agent


def _skip_if_intake_failed(callback_context):
    """Stop the specialists when intake validation failed."""
    profile = str(callback_context.state.get("data_profile", ""))
    if re.search(r"validation status\W*FAILED", profile, re.IGNORECASE):
        return types.Content(
            role="model",
            parts=[types.Part(text="Specialists skipped: intake validation FAILED.")],
        )
    return None


specialists = SequentialAgent(
    name="specialists",
    description="Runs anomaly, vendor, ratio and policy specialists (sequential for free-tier quota).",
    sub_agents=[anomaly_agent, vendor_agent, ratio_agent, policy_agent],
    before_agent_callback=_skip_if_intake_failed,
)
