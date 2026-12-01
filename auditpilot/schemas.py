"""Pydantic models for audit findings and risk scoring."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Status = Literal["open", "confirmed", "needs_evidence", "dropped"]


class ProposedFinding(BaseModel):
    """What the risk agent proposes. Amounts and scores are added later by code."""

    id: str = Field(description="Short unique id such as F-001")
    category: str = Field(description="e.g. duplicate_payment, split_payment, self_approval, ghost_vendor, bank_overlap, weekend_round, trial_balance, suspicious_text, ratio")
    title: str
    entry_ids: list[str] = Field(description="ids exactly as returned by the specialist tools")
    evidence: list[str] = Field(description="tool results referenced, e.g. 'find_duplicates: 10 clusters' or 'POL-3'")
    likelihood: int = Field(description="1 to 5, from the rubric")
    impact: int = Field(description="1 to 5, from the rubric")
    rationale: str


class ProposedFindings(BaseModel):
    findings: list[ProposedFinding]


class Finding(BaseModel):
    """Final finding. amount_at_risk_inr and score are computed in code only."""

    id: str
    category: str
    title: str
    entry_ids: list[str] = Field(min_length=1)
    evidence: list[str]
    amount_at_risk_inr: float = Field(ge=0)
    likelihood: int = Field(ge=1, le=5)
    impact: int = Field(ge=1, le=5)
    score: int = Field(ge=1, le=25)
    risk_band: Literal["low", "medium", "high"]
    rationale: str
    status: Status = "open"
    review_reason: str = ""
