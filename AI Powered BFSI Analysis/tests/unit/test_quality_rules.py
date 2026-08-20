"""Unit tests for src.quality.rules using small handcrafted fixtures."""

from __future__ import annotations

import pandas as pd
import pytest

from src.quality import rules


class TestFindFailedTestCases:
    @pytest.mark.parametrize(
        ("execution_status", "expect_flagged"),
        [("FAIL", True), ("PASS", False), ("NOT_RUN", False), ("BLOCKED", False)],
    )
    def test_only_fail_status_is_flagged(
        self, execution_status: str, expect_flagged: bool
    ) -> None:
        test_cases = pd.DataFrame(
            {"test_case_id": ["TC1"], "execution_status": [execution_status]}
        )
        flagged = rules.find_failed_test_cases(test_cases)
        assert flagged.empty != expect_flagged

    def test_flagged_rows_carry_rule_id_and_reason(self) -> None:
        test_cases = pd.DataFrame(
            {"test_case_id": ["TC1"], "execution_status": ["FAIL"]}
        )
        flagged = rules.find_failed_test_cases(test_cases)
        row = flagged.iloc[0]
        assert row["rule_id"] == "FAILED-TEST-CASE"
        assert row["reason"] == "execution_status is FAIL"
