# AuditPilot Audit Memo
**Entity:** Kaveri Precision Components Pvt. Ltd. (fictional), FY 2025-26
**Status:** FINAL
**Generated:** 2026-12-01

> DRAFT prepared by AI agents on synthetic data. It is not final until a human reviewer approves it.
<!--NUMBER_CHECK-->

## 1. Scope and Data
- row_count: 6,000
- invalid_row_count: 0
- date_min: 2025-04-01
- date_max: 2026-03-31
- total_debit_inr: 248,126,921.18
- total_credit_inr: 247,981,921.18
- total_imbalance_inr: 145,000.00
- mismatch_count: 1

## 2. Executive Summary
Demo.

## 3. Confirmed Findings (1, ranked by score)

### 1. F-001 - Self-approved entries
- Category: self_approval
- Risk: score 20 (high), likelihood 5 x impact 4
- Amount at risk: INR 172,738.27
- Evidence ids: ENT-0294, ENT-0875, ENT-1485, ENT-2077, ENT-2661, ENT-3249, ENT-3845, ENT-4476
- Evidence: check_approval_limits: 8 self-approved; POL-3
- Rationale: Violates POL-3.
- Skeptic review: ids exist

## 4. Findings Pending Evidence (0)

None.

## 5. Recommended Actions
- Enforce POL-3.

## 6. Limitations
- Prototype built on a fictional company and synthetic data; not an audit methodology.
- Tests are screening procedures; flagged items need human investigation before any conclusion.
- LLM steps are non-deterministic; amounts and scores are computed by code from tool output.

## Appendix A: Dropped Findings
None.

## Sign-off
- Decision: approve
- Reviewer: Roshan
- Time (UTC): 2026-12-01T05:43:47+00:00
- Comment: none
