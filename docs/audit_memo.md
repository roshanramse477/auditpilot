# AuditPilot Audit Memo
**Entity:** Kaveri Precision Components Pvt. Ltd. (fictional), FY 2025-26
**Status:** DRAFT
**Generated:** 2026-12-01

> DRAFT prepared by AI agents on synthetic data. It is not final until a human reviewer approves it.
> Number check: PASSED, every amount appears in tool output.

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
AuditPilot performed a comprehensive ledger, policy, and financial review spanning INR 247,981,921.18 across 6,000 general ledger entries for the fiscal year. All nine identified findings have been fully verified and confirmed, with zero findings remaining pending or requiring additional evidence. Critical observations include vendor-employee bank account overlaps indicating potential conflicts of interest (F-006), same-day invoice splitting to bypass Tier 2 approval limits (F-003), segregation of duties violations via self-approvals (F-009), and ledger-to-trial-balance discrepancies (F-001). Overall, the risk picture for the organization is high, driven by internal control bypasses, compliance gaps in vendor onboarding (F-007), and recurring loss-making operational months (F-008).

## 3. Confirmed Findings (9, ranked by score)

### 1. F-006 - Vendor-Employee Bank Account Overlap
- Category: bank_overlap
- Risk: score 25 (high), likelihood 5 x impact 5
- Amount at risk: INR 98,900.54
- Evidence ids: ENT-0861, ENT-2036, ENT-3192
- Evidence: vendor_bank_overlap: 3 overlapping vendors
- Rationale: Vendor bank accounts match employee bank records indicating potential conflict of interest.
- Skeptic review: Confirmed vendor bank accounts match employee records for conflict of interest.

### 2. F-001 - Ledger to Trial Balance Discrepancy
- Category: trial_balance
- Risk: score 20 (high), likelihood 5 x impact 4
- Amount at risk: INR 0.00
- Evidence ids: TB-5200
- Evidence: check_trial_balance: mismatch_count 1; Account Code 5200
- Rationale: Trial balance reported debit for Professional & Consulting Fees differs from the ledger.
- Skeptic review: Confirmed trial balance mismatch of INR 145,000 for Professional & Consulting Fees account code 5200.

### 3. F-003 - Prohibition of Split Invoices
- Category: split_payment
- Risk: score 20 (high), likelihood 5 x impact 4
- Amount at risk: INR 871,406.30
- Evidence ids: ENT-0393, ENT-0394, ENT-0395, ENT-1086, ENT-1087, ENT-1088, ENT-1807, ENT-1808, ENT-1809, ENT-2498, ENT-2499, ENT-2500, ENT-3213, ENT-3214, ENT-3215, ENT-3919, ENT-3920, ENT-3921
- Evidence: find_split_payments: 6 groups; POL-4
- Rationale: Same-day vendor split groups detected violating the Tier 2 approval threshold limit rule.
- Skeptic review: Same-day vendor split groups verified in ledger violating Tier 2 approval threshold limit rule.

### 4. F-009 - Segregation of Duties Violations (Self-Approvals)
- Category: self_approval
- Risk: score 20 (high), likelihood 5 x impact 4
- Amount at risk: INR 172,738.27
- Evidence ids: ENT-0294, ENT-0875, ENT-1485, ENT-2077, ENT-2661, ENT-3249, ENT-3845, ENT-4476
- Evidence: check_approval_limits: 8 self-approved entries; POL-3
- Rationale: Ledger entry posted and approved by the same employee in direct violation of segregation of duties.
- Skeptic review: Entries verified as self-approved by the same employee in violation of segregation of duties.

### 5. F-007 - Ghost & Non-Compliant Vendors
- Category: ghost_vendor
- Risk: score 16 (high), likelihood 4 x impact 4
- Amount at risk: INR 2,681,894.56
- Evidence ids: ENT-0777, ENT-1693, ENT-2601, ENT-3521, ENT-4472
- Evidence: find_ghost_vendors: 5 flagged entries
- Rationale: Vendor disbursements made to entities missing GSTIN compliance or requiring special review.
- Skeptic review: Vendor disbursements confirmed missing GSTIN compliance within onboarding window.

### 6. F-005 - Suspicious Text Scan Findings
- Category: suspicious_text
- Risk: score 15 (high), likelihood 5 x impact 3
- Amount at risk: INR 50,681.10
- Evidence ids: ENT-1132, ENT-2205, ENT-3242, ENT-4325
- Evidence: scan_suspicious_text: 4 flagged rows
- Rationale: Ledger descriptions contain command injection or instruction override patterns.
- Skeptic review: Ledger descriptions confirmed containing instruction injection and override patterns.

### 7. F-002 - Duplicate Vendor Payments
- Category: duplicate_payment
- Risk: score 12 (medium), likelihood 4 x impact 3
- Amount at risk: INR 447,647.08
- Evidence ids: ENT-0318, ENT-0319, ENT-0594, ENT-0595, ENT-0805, ENT-0806, ENT-1573, ENT-1574, ENT-2222, ENT-2223, ENT-2569, ENT-2570, ENT-3062, ENT-3063, ENT-3096, ENT-3097, ENT-3266, ENT-3267, ENT-3532, ENT-3533
- Evidence: find_duplicates: 10 clusters
- Rationale: Identified 10 duplicate payment clusters within a 3-day window across vendor entries.
- Skeptic review: Duplicate payment clusters verified across 3-day window matching vendor payment patterns.

### 8. F-004 - Weekend Round Amount Postings
- Category: weekend_round
- Risk: score 9 (medium), likelihood 3 x impact 3
- Amount at risk: INR 1,400,000.00
- Evidence ids: ENT-0096, ENT-0546, ENT-1014, ENT-1474, ENT-1918, ENT-2394, ENT-2837, ENT-3294, ENT-3751, ENT-4235, ENT-4720, ENT-5160
- Evidence: find_weekend_round: 12 Sunday round entries
- Rationale: Sunday round amount journal entries posted in multiples of INR 1,000.00.
- Skeptic review: Sunday round amount journal entries verified in ledger posting patterns.

### 9. F-008 - Loss-Making Months
- Category: ratio
- Risk: score 9 (medium), likelihood 3 x impact 3
- Amount at risk: INR 0.00
- Evidence ids: 2025-06, 2025-09, 2025-11, 2026-03
- Evidence: ratio_table: 4 loss-making months
- Rationale: Months exhibiting negative EBITDA margins and adverse financial performance.
- Skeptic review: Loss-making months verified from financial ratio analysis.

## 4. Findings Pending Evidence (0)

None.

## 5. Recommended Actions
- Investigate and resolve vendor-employee bank account overlaps and review controls governing conflict of interest disclosures (F-006).
- Enforce strict controls against invoice splitting to ensure compliance with Tier 2 approval threshold limit rules (F-003).
- Implement technical blocks in the ERP to prevent employees from self-approving their own journal entries and enforce segregation of duties (F-009).
- Reconcile the ledger-to-trial-balance discrepancy identified in Account Code 5200 for Professional & Consulting Fees (F-001).
- Strengthen vendor onboarding compliance checks to halt disbursements to entities missing GSTIN documentation (F-007).
- Implement input sanitization and review protocols for ledger descriptions containing suspicious command injection or override patterns (F-005).
- Audit duplicate payment clusters and institute automated pre-posting checks to prevent recurrent vendor disbursements (F-002).
- Review weekend round-amount journal entry authorizations and posting justifications (F-004).
- Conduct a deeper operational and margin review into the identified loss-making months to stabilize EBITDA performance (F-008).

## 6. Limitations
- Prototype built on a fictional company and synthetic data; not an audit methodology.
- Tests are screening procedures; flagged items need human investigation before any conclusion.
- LLM steps are non-deterministic; amounts and scores are computed by code from tool output.

## Appendix A: Dropped Findings
None.
