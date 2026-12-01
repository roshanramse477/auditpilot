"""Human sign-off for docs/audit_memo.md. Run: python scripts/signoff.py"""

import argparse

from auditpilot.tools.memo import MEMO_PATH, apply_signoff, read_status

parser = argparse.ArgumentParser(description="Approve, request changes to, or reject the audit memo.")
parser.add_argument("--decision", choices=["approve", "request_changes", "reject"])
parser.add_argument("--reviewer")
parser.add_argument("--comment", default="")
args = parser.parse_args()

print(f"Memo: {MEMO_PATH}  Status: {read_status()}")
decision = args.decision
if not decision:
    choice = input("Decision [a]pprove / [c]hanges / [r]eject: ").strip().lower()
    decision = {"a": "approve", "c": "request_changes", "r": "reject"}.get(choice[:1])
    if not decision:
        raise SystemExit("No valid decision given.")
reviewer = args.reviewer or input("Reviewer name: ")
comment = args.comment or (input("Comment (optional): ") if not args.decision else "")
record = apply_signoff(decision, reviewer, comment)
print(f"Recorded: {record['decision']} by {record['reviewer']} -> status {read_status()}")
