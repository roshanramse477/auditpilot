"""Root ADK entry point for AuditPilot.

Pipeline (fixed order, no LLM deciding the sequence):
intake_agent -> specialists -> risk_agent -> skeptic_loop -> report_agent (DRAFT memo; a human signs off separately).
"""

from __future__ import annotations

from google.adk.agents import SequentialAgent

from auditpilot.agents.intake import intake_agent
from auditpilot.agents.report import report_agent
from auditpilot.agents.risk import risk_agent
from auditpilot.agents.skeptic import skeptic_loop
from auditpilot.agents.specialists import specialists

audit_lead = SequentialAgent(
    name="audit_lead",
    description=(
        "Lead AuditPilot pipeline: validates data first, runs the specialists, "
        "then scores and ranks the findings."
    ),
    sub_agents=[intake_agent, specialists, risk_agent, skeptic_loop, report_agent],
)

root_agent = audit_lead

from auditpilot.callbacks import attach_callbacks  # noqa: E402

root_agent = attach_callbacks(root_agent)
