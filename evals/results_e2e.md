# End-to-end evaluation (full LLM pipeline, synthetic data)

Runs attempted: 1, completed: 1

| anomaly | run 1 | mean |
|---|---|---|
| duplicate_payment | 100% | 100% |
| ghost_vendor | 100% | 100% |
| prompt_injection | 100% | 100% |
| self_approved | 100% | 100% |
| shared_bank_account | 100% | 100% |
| split_payment | 100% | 100% |
| sunday_round_posting | 100% | 100% |
| trial_balance_gap | 100% | 100% |

Entry-level precision per run: 81%
(duplicate pairs flag both entries, so entry-level precision understates pair-level precision)

Memo number check per run: {'ok': True, 'unsupported': []}
