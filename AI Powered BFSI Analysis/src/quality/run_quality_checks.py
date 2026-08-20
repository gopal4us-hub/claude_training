"""Orchestrates every Lab 5 test-quality rule check over loaded datasets.

Keeps src.quality.rules pure/unit-testable while this module owns wiring
rules together with the loaded DataFrame.
"""

from __future__ import annotations

import pandas as pd

from src.quality import rules

EXPECTED_OUTPUT_FILES: dict[str, tuple[str, str]] = {
    "failed_test_cases": ("failed_test_cases.csv", "test_case_id"),
}


def run_all_checks(test_cases: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Run every Lab 5 rule and return {rule_output_name: flagged_rows}."""
    return {
        "failed_test_cases": rules.find_failed_test_cases(test_cases),
    }
