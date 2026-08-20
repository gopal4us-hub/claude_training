"""Unit tests for src.quality.analysis - the descriptive-only hotspot report.

This is a structural/shape test, not a ground-truth-matching test: no ground
truth exists for "failure hotspots" (see the Lab 5 plan - the failure-rate
distribution is roughly uniform, not a real cluster), so what's being
verified here is that the ranking/rate math is correct and respects top_n,
not that it matches an answer key.
"""

from __future__ import annotations

import pandas as pd

from src.quality.analysis import rank_failure_hotspots


class TestRankFailureHotspots:
    def test_failure_rate_and_count_are_computed_per_group(self) -> None:
        test_cases = pd.DataFrame(
            {
                "test_module": ["Login", "Login", "Login", "UPI"],
                "test_type": ["UNIT", "UNIT", "UNIT", "API"],
                "execution_status": ["FAIL", "FAIL", "PASS", "PASS"],
            }
        )
        ranked = rank_failure_hotspots(test_cases, top_n=10)
        login_row = ranked.loc[ranked["test_module"] == "Login"].iloc[0]
        assert login_row["total_count"] == 3
        assert login_row["failure_count"] == 2
        assert login_row["failure_rate"] == 2 / 3

    def test_sorted_descending_by_failure_rate_and_capped_at_top_n(self) -> None:
        test_cases = pd.DataFrame(
            {
                "test_module": ["Login", "Login", "UPI", "UPI"],
                "test_type": ["UNIT", "UNIT", "API", "API"],
                "execution_status": ["FAIL", "PASS", "PASS", "PASS"],
            }
        )
        ranked = rank_failure_hotspots(test_cases, top_n=1)
        assert len(ranked) == 1
        assert ranked.iloc[0]["test_module"] == "Login"

    def test_group_with_no_failures_has_zero_rate_not_missing(self) -> None:
        test_cases = pd.DataFrame(
            {
                "test_module": ["UPI", "UPI"],
                "test_type": ["API", "API"],
                "execution_status": ["PASS", "PASS"],
            }
        )
        ranked = rank_failure_hotspots(test_cases, top_n=10)
        row = ranked.iloc[0]
        assert row["failure_count"] == 0
        assert row["failure_rate"] == 0.0
