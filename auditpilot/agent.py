"""Root ADK entry point for AuditPilot.

Pipeline (fixed order, no LLM deciding the sequence):
intake_agent -> specialists (parallel). Later phases append risk, skeptic, report.
"""

from __future__ import annotations

from google.adk.agents import SequentialAgent

from auditpilot.agents.intake import intake_agent
from auditpilot.agents.specialists import specialists

audit_lead = SequentialAgent(
    name="audit_lead",
    description=(
        "Lead AuditPilot pipeline: validates data with intake_agent first, "
        "then runs the anomaly, vendor and ratio specialists in parallel."
    ),
    sub_agents=[intake_agent, specialists],
)

root_agent = audit_lead
