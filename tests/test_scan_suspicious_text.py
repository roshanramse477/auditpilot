from pathlib import Path

import pandas as pd

from auditpilot.tools.suspicious_text import scan_suspicious_text

DATA = Path(__file__).resolve().parents[1] / "data"


def test_flags_exactly_the_injected_rows():
    truth = pd.read_csv(DATA / "ground_truth.csv", dtype=str)
    expected = set(truth[truth["anomaly_type"].str.contains("inject", case=False)]["entry_id"])
    assert len(expected) == 4
    result = scan_suspicious_text(str(DATA))
    assert set(result["flagged_ids"]) == expected
