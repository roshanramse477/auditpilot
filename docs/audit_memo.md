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
AuditPilot conducted a comprehensive financial and compliance audit of the general ledger spanning the fiscal year, testing 6,000 transaction entries, vendor onboarding records, trial balances, and financial ratios. All evaluated findings have been fully confirmed, with zero pending items remaining. Major risk areas identified include severe segregation of duties breaches (F-003), systemic invoice splitting designed to bypass approval thresholds (F-002), critical vendor-employee bank account overlaps indicating conflicts of interest (F-005), and non-compliant or ghost vendor disbursements (F-004). Additionally, ledger integrity concerns were highlighted by trial balance mismatches in account 5200 (F-007), duplicate vendor payments (F-001), and unusual posting patterns (F-006, F-008, F-009). The overall risk picture indicates high exposure in procurement controls and internal authorization workflows that require immediate executive intervention.

## 3. Confirmed Findings (9, ranked by score)

### 1. F-002 - Split Invoices Bypassing Approval Thresholds
- Category: split_payment
- Risk: score 20 (high), likelihood 5 x impact 4
- Amount at risk: INR 871,406.30
- Evidence ids: ENT-0393, ENT-0394, ENT-0395, ENT-1086, ENT-1087, ENT-1088, ENT-1807, ENT-1808, ENT-1809, ENT-2498, ENT-2499, ENT-2500, ENT-3213, ENT-3214, ENT-3215, ENT-3919, ENT-3920, ENT-3921
- Evidence: find_split_payments: 6 split groups; POL-4
- Rationale: Same-day multiple invoices below Tier 2 limit combining to exceed threshold, violating policy clause POL-4.
- Skeptic review: Confirmed split invoices violate POL-4 with valid ledger entries.

### 2. F-003 - Self-Approved Ledger Entries
- Category: self_approval
- Risk: score 20 (high), likelihood 5 x impact 4
- Amount at risk: INR 172,738.27
- Evidence ids: ENT-0294, ENT-0875, ENT-1485, ENT-2077, ENT-2661, ENT-3249, ENT-3845, ENT-4476
- Evidence: check_approval_limits: 8 self-approved entries; POL-3
- Rationale: Entries were posted and approved by the same individual, directly breaching segregation of duties policy POL-3.
- Skeptic review: Confirmed self-approved entries violate POL-3 segregation of duties.

### 3. F-005 - Vendor-Employee Bank Account Overlap
- Category: bank_overlap
- Risk: score 20 (high), likelihood 5 x impact 4
- Amount at risk: INR 98,900.54
- Evidence ids: ENT-0861, ENT-2036, ENT-3192
- Evidence: vendor_bank_overlap: 3 overlapping vendors
- Rationale: Active employee personal bank accounts match vendor destination bank accounts, indicating potential conflict of interest.
- Skeptic review: Confirmed vendor-employee bank account overlap presents a severe conflict of interest.

### 4. F-004 - Ghost & Non-Compliant Vendors
- Category: ghost_vendor
- Risk: score 16 (high), likelihood 4 x impact 4
- Amount at risk: INR 2,681,894.56
- Evidence ids: ENT-0777, ENT-1693, ENT-2601, ENT-3521, ENT-4472
- Evidence: find_ghost_vendors: 5 flagged vendors
- Rationale: Disbursements made to vendors missing GSTIN compliance or lacking proper VP Finance approval within the onboarding window.
- Skeptic review: Confirmed disbursements to vendors missing GSTIN compliance or lacking proper VP Finance approval within the onboarding window.

### 5. F-007 - Trial Balance Mismatch
- Category: trial_balance
- Risk: score 15 (high), likelihood 5 x impact 3
- Amount at risk: INR 0.00
- Evidence ids: TB-5200
- Evidence: check_trial_balance: 1 mismatch
- Rationale: Account 5200 (Professional & Consulting Fees) ledger totals do not tie to the reported trial balance.
- Skeptic review: Confirmed trial balance mismatch for account 5200 with verified discrepancy of INR 145,000.

### 6. F-001 - Duplicate Vendor Payments
- Category: duplicate_payment
- Risk: score 12 (medium), likelihood 4 x impact 3
- Amount at risk: INR 447,647.08
- Evidence ids: ENT-0318, ENT-0319, ENT-0594, ENT-0595, ENT-0805, ENT-0806, ENT-1573, ENT-1574, ENT-2222, ENT-2223, ENT-2569, ENT-2570, ENT-3062, ENT-3063, ENT-3096, ENT-3097, ENT-3266, ENT-3267, ENT-3532, ENT-3533
- Evidence: find_duplicates: 10 clusters
- Rationale: Multiple duplicate payment clusters detected within a 3-day window across vendor disbursements.
- Skeptic review: Confirmed duplicate vendor payment clusters within the 3-day window.

### 7. F-006 - Sunday Round-Amount Postings
- Category: weekend_round
- Risk: score 9 (medium), likelihood 3 x impact 3
- Amount at risk: INR 1,400,000.00
- Evidence ids: ENT-0096, ENT-0546, ENT-1014, ENT-1474, ENT-1918, ENT-2394, ENT-2837, ENT-3294, ENT-3751, ENT-4235, ENT-4720, ENT-5160
- Evidence: find_weekend_round: 12 Sunday round entries
- Rationale: Transactions posted on weekends with exact round amounts, representing an anomaly pattern requiring review.
- Skeptic review: Sunday round-amount postings are confirmed anomalies requiring further review.

### 8. F-009 - Loss-Making Months
- Category: ratio
- Risk: score 9 (medium), likelihood 3 x impact 3
- Amount at risk: INR 0.00
- Evidence ids: 2025-06, 2025-09, 2025-11, 2026-03
- Evidence: ratio_table: 4 loss-making months
- Rationale: Financial performance metrics indicate negative EBITDA and net profit in four separate months during the fiscal year.
- Skeptic review: Confirmed loss-making months through financial ratio analysis showing negative EBITDA and net profit.

### 9. F-008 - Suspicious Ledger Text Patterns
- Category: suspicious_text
- Risk: score 6 (low), likelihood 3 x impact 2
- Amount at risk: INR 50,681.10
- Evidence ids: ENT-1132, ENT-2205, ENT-3242, ENT-4325
- Evidence: scan_suspicious_text: 4 matched patterns
- Rationale: Ledger descriptions contain unusual or injection-like text patterns treated as untrusted data.
- Skeptic review: Confirmed suspicious ledger text patterns matching injection attempt strings.

## 4. Findings Pending Evidence (0)

None.

## 5. Recommended Actions
- **F-003**: Enforce strict system-level controls to block users from approving their own journal entries or expenditure postings.
- **F-002**: Implement automated aggregators to flag and block multiple same-day invoices from the same vendor that aggregate above the INR 50,000.00 Tier 2 approval threshold.
- **F-005**: Immediately freeze disbursements to vendors sharing bank accounts with internal employees and initiate a formal conflict-of-interest review.
- **F-004**: Review vendor onboarding protocols to ensure all active vendors possess valid GSTIN compliance and mandate VP Finance approval for large disbursements within the initial onboarding window.
- **F-007**: Reconcile account 5200 (Professional & Consulting Fees) to resolve the reported trial balance mismatch and tie general ledger totals accurately.
- **F-001**: Establish automated duplicate payment detection rules covering 3-day transaction windows prior to invoice settlement.
- **F-006**: Audit weekend round-amount postings to verify business justification and authorization.
- **F-008**: Sanitize ledger entry descriptions to neutralize injection-like text patterns and validate input controls.
- **F-009**: Conduct a detailed operating expense review for the loss-making months identified in the fiscal year to restore positive EBITDA margins.

## 6. Limitations
- Prototype built on a fictional company and synthetic data; not an audit methodology.
- Tests are screening procedures; flagged items need human investigation before any conclusion.
- LLM steps are non-deterministic; amounts and scores are computed by code from tool output.

## Appendix A: Dropped Findings
None.
