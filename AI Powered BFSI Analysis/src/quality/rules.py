"""Test-case quality rules (Lab 5).

``execution_status`` is the actual recorded outcome of the test run, not a
redundant echo of a hidden generator field, so reading it directly is not
circular the way Lab 4's ``sla_breached`` column would have been.
"""

from __future__ import annotations

import pandas as pd


def find_failed_test_cases(test_cases: pd.DataFrame) -> pd.DataFrame:
    """Flag test cases whose last recorded execution_status is FAIL."""
    failed_mask = test_cases["execution_status"] == "FAIL"
    flagged = test_cases.loc[failed_mask, ["test_case_id"]].copy()
    flagged["rule_id"] = "FAILED-TEST-CASE"
    flagged["reason"] = "execution_status is FAIL"
    return flagged.reset_index(drop=True)
