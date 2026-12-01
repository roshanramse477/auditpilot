from pathlib import Path

import pytest

from auditpilot.tools import check_approval_limits
from auditpilot.tools.policy import retrieve_policy

DATA = str(Path(__file__).resolve().parents[1] / "data")

QUESTIONS = [
    ("Can the employee who posts an entry also approve it? self approval", "POL-3"),
    ("Is splitting one purchase into several invoices below 50,000 allowed?", "POL-4"),
    ("How do we prevent duplicate payments to a vendor?", "POL-5"),
    ("Is a payment allowed to a vendor without GSTIN or PAN?", "POL-6"),
    ("Vendor bank account same as an employee's account", "POL-7"),
    ("Are manual round-amount postings allowed on Sundays?", "POL-8"),
    ("Must the trial balance debits and credits match?", "POL-9"),
    # queries the policy_agent instruction uses
    ("self approval segregation of duties", "POL-3"),
    ("splitting invoices below approval threshold", "POL-4"),
]


@pytest.mark.parametrize("query,expected", QUESTIONS)
def test_right_clause_is_top1(query, expected):
    result = retrieve_policy(query, 3, DATA)
    assert result["results"], "no clauses returned"
    assert result["results"][0]["clause_id"] == expected


def test_all_ten_clauses_indexed_and_clean():
    result = retrieve_policy("policy", 10, DATA)
    assert result["stats"]["clauses_indexed"] == 10
    for item in result["results"]:
        assert item["quote"] and "*" not in item["quote"]


def test_k_is_respected_and_unmatched_query_returns_nothing():
    assert len(retrieve_policy("approval limit", 2, DATA)["results"]) <= 2
    assert retrieve_policy("zzzz qqqq", 3, DATA)["results"] == []


def test_missing_policy_file_fails(tmp_path):
    assert retrieve_policy("approval", 3, str(tmp_path))["status"] == "FAILED"


def test_eight_self_approved_entries_have_a_policy_clause():
    stats = check_approval_limits(DATA)["stats"]
    assert stats["self_approved_count"] == 8
    assert retrieve_policy("self approval segregation of duties", 1, DATA)["results"][0]["clause_id"] == "POL-3"
