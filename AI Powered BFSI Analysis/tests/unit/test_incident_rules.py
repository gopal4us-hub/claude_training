"""Unit tests for src.incidents.rules using small handcrafted fixtures covering
the clean case, the dirty case, and boundary edge cases per rule.
"""

from __future__ import annotations

from datetime import datetime

import pandas as pd
import pytest

from src.incidents import rules


def _flagged_ids(flagged: pd.DataFrame, id_column: str) -> set[str]:
    return set(flagged[id_column])


def _incident(
    incident_id: str,
    incident_status: str,
    severity: str = "SEV3",
    reported_datetime: datetime = datetime(2026, 1, 1, 0, 0, 0),
    resolved_datetime: datetime | None = None,
    application_module: str = "KYC",
    assigned_team: str = "Fraud & Risk",
    root_cause: str | None = None,
) -> dict:
    return {
        "incident_id": incident_id,
        "incident_status": incident_status,
        "severity": severity,
        "reported_datetime": pd.Timestamp(reported_datetime),
        "resolved_datetime": pd.Timestamp(resolved_datetime) if resolved_datetime else pd.NaT,
        "application_module": application_module,
        "assigned_team": assigned_team,
        "root_cause": root_cause,
    }


REFERENCE_DATA = pd.DataFrame(
    [
        {"reference_type": "SLA_RULE", "code": "SEV1", "attribute_1": "4"},
        {"reference_type": "SLA_RULE", "code": "SEV2", "attribute_1": "8"},
        {"reference_type": "SLA_RULE", "code": "SEV3", "attribute_1": "24"},
        {"reference_type": "SLA_RULE", "code": "SEV4", "attribute_1": "72"},
    ]
)


class TestFindStatusDateConflicts:
    def test_closed_without_resolved_datetime_is_a_conflict(self) -> None:
        incidents = pd.DataFrame([_incident("I1", "CLOSED", resolved_datetime=None)])
        flagged = rules.find_status_date_conflicts(incidents)
        assert _flagged_ids(flagged, "incident_id") == {"I1"}

    def test_closed_with_resolved_datetime_is_clean(self) -> None:
        incidents = pd.DataFrame(
            [_incident("I1", "CLOSED", resolved_datetime=datetime(2026, 1, 2))]
        )
        assert rules.find_status_date_conflicts(incidents).empty

    def test_open_with_resolved_datetime_is_a_conflict(self) -> None:
        incidents = pd.DataFrame(
            [_incident("I1", "OPEN", resolved_datetime=datetime(2026, 1, 2))]
        )
        flagged = rules.find_status_date_conflicts(incidents)
        assert _flagged_ids(flagged, "incident_id") == {"I1"}

    def test_open_without_resolved_datetime_is_clean(self) -> None:
        incidents = pd.DataFrame([_incident("I1", "OPEN", resolved_datetime=None)])
        assert rules.find_status_date_conflicts(incidents).empty


class TestFindSlowApiCalls:
    @pytest.mark.parametrize(("response_time_ms", "expect_flagged"), [(2000, False), (2001, True)])
    def test_boundary_at_threshold(self, response_time_ms: int, expect_flagged: bool) -> None:
        api_logs = pd.DataFrame({"log_id": ["A1"], "response_time_ms": [response_time_ms]})
        flagged = rules.find_slow_api_calls(api_logs, threshold_ms=2000)
        assert flagged.empty != expect_flagged


class TestFind5xxApiFailures:
    @pytest.mark.parametrize(("response_code", "expect_flagged"), [(499, False), (500, True)])
    def test_boundary_at_500(self, response_code: int, expect_flagged: bool) -> None:
        api_logs = pd.DataFrame({"log_id": ["A1"], "response_code": [response_code]})
        flagged = rules.find_5xx_api_failures(api_logs, min_status=500)
        assert flagged.empty != expect_flagged


class TestFindSlaBreaches:
    def test_elapsed_exactly_equal_to_sla_hours_is_not_breached(self) -> None:
        incidents = pd.DataFrame(
            [
                _incident(
                    "I1",
                    "CLOSED",
                    severity="SEV3",
                    reported_datetime=datetime(2026, 1, 1, 0, 0, 0),
                    resolved_datetime=datetime(2026, 1, 2, 0, 0, 0),  # exactly 24h
                )
            ]
        )
        flagged = rules.find_sla_breaches(incidents, REFERENCE_DATA, datetime(2026, 8, 5))
        assert flagged.empty

    def test_one_minute_over_sla_hours_is_breached(self) -> None:
        incidents = pd.DataFrame(
            [
                _incident(
                    "I1",
                    "CLOSED",
                    severity="SEV3",
                    reported_datetime=datetime(2026, 1, 1, 0, 0, 0),
                    resolved_datetime=datetime(2026, 1, 2, 0, 1, 0),  # 24h1m
                )
            ]
        )
        flagged = rules.find_sla_breaches(incidents, REFERENCE_DATA, datetime(2026, 8, 5))
        assert _flagged_ids(flagged, "incident_id") == {"I1"}

    def test_still_open_incident_exceeding_sla_by_cutoff_is_breached(self) -> None:
        incidents = pd.DataFrame(
            [
                _incident(
                    "I1",
                    "OPEN",
                    severity="SEV1",  # 4h SLA
                    reported_datetime=datetime(2026, 8, 1, 0, 0, 0),
                    resolved_datetime=None,
                )
            ]
        )
        flagged = rules.find_sla_breaches(incidents, REFERENCE_DATA, datetime(2026, 8, 5))
        assert _flagged_ids(flagged, "incident_id") == {"I1"}

    def test_still_open_incident_within_sla_by_cutoff_is_clean(self) -> None:
        incidents = pd.DataFrame(
            [
                _incident(
                    "I1",
                    "OPEN",
                    severity="SEV4",  # 72h SLA
                    reported_datetime=datetime(2026, 8, 4, 12, 0, 0),
                    resolved_datetime=None,
                )
            ]
        )
        flagged = rules.find_sla_breaches(incidents, REFERENCE_DATA, datetime(2026, 8, 5))
        assert flagged.empty

    def test_status_date_conflict_incident_is_excluded_regardless_of_elapsed_time(self) -> None:
        incidents = pd.DataFrame(
            [
                _incident(
                    "I1",
                    "CLOSED",
                    severity="SEV1",  # 4h SLA - would be a massive breach if evaluated
                    reported_datetime=datetime(2026, 1, 1, 0, 0, 0),
                    resolved_datetime=None,  # CLOSED with no resolved_datetime = conflict
                )
            ]
        )
        flagged = rules.find_sla_breaches(incidents, REFERENCE_DATA, datetime(2026, 8, 5))
        assert flagged.empty
