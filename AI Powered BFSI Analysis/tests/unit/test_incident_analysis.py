"""Unit tests for src.incidents.analysis - the descriptive-only reports.

These are structural/shape tests, not ground-truth-matching tests: no ground
truth exists for "recurring error codes" or "probable root causes" (see the
Lab 4 plan), so what's being verified here is that the functions never
fabricate a value (e.g. a root_cause for an open incident) and behave
correctly on ties/limits, not that they match an answer key.
"""

from __future__ import annotations

import pandas as pd

from src.incidents.analysis import (
    find_undetermined_root_causes,
    rank_recurring_error_codes,
    summarize_root_causes,
)


class TestRankRecurringErrorCodes:
    def test_returns_rows_sorted_descending_and_capped_at_top_n(self) -> None:
        application_logs = pd.DataFrame(
            {
                "application_module": ["KYC", "KYC", "KYC", "API Gateway", "API Gateway"],
                "error_code": ["E100", "E100", "E100", "E101", "E101"],
            }
        )
        # add a rarer combination so there are 2 groups total, capped at top_n=1
        reference_data = pd.DataFrame(
            {
                "reference_type": ["ERROR_CODE", "ERROR_CODE"],
                "code": ["E100", "E101"],
                "description": ["INVALID_CUSTOMER", "ACCOUNT_NOT_FOUND"],
            }
        )
        ranked = rank_recurring_error_codes(application_logs, reference_data, top_n=1)
        assert len(ranked) == 1
        assert ranked.iloc[0]["application_module"] == "KYC"
        assert ranked.iloc[0]["error_code"] == "E100"
        assert ranked.iloc[0]["occurrence_count"] == 3
        assert ranked.iloc[0]["error_description"] == "INVALID_CUSTOMER"

    def test_null_error_code_rows_are_excluded(self) -> None:
        application_logs = pd.DataFrame(
            {"application_module": ["KYC", "KYC"], "error_code": ["E100", None]}
        )
        reference_data = pd.DataFrame(
            {"reference_type": ["ERROR_CODE"], "code": ["E100"], "description": ["X"]}
        )
        ranked = rank_recurring_error_codes(application_logs, reference_data, top_n=10)
        assert ranked["occurrence_count"].sum() == 1


class TestSummarizeRootCauses:
    def test_only_closed_or_resolved_rows_are_included(self) -> None:
        incidents = pd.DataFrame(
            {
                "incident_id": ["I1", "I2"],
                "incident_status": ["CLOSED", "OPEN"],
                "application_module": ["KYC", "KYC"],
                "assigned_team": ["Fraud & Risk", "Fraud & Risk"],
                # an OPEN incident should never have a root_cause in real data, but
                # even if one leaked in it must not appear in the closed-only summary
                "root_cause": ["Code Defect", "Code Defect"],
            }
        )
        summary = summarize_root_causes(incidents)
        assert summary["incident_count"].sum() == 1
        assert set(summary["application_module"]) == {"KYC"}


class TestFindUndeterminedRootCauses:
    def test_returns_only_null_root_cause_rows(self) -> None:
        incidents = pd.DataFrame(
            {
                "incident_id": ["I1", "I2"],
                "root_cause": [None, "Code Defect"],
            }
        )
        flagged = find_undetermined_root_causes(incidents)
        assert set(flagged["incident_id"]) == {"I1"}
        assert "root_cause" not in flagged.columns  # never carries a guessed value
