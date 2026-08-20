"""Production-incident and API/application-log business-rule checks (Lab 4).

Every function is pure, takes already-loaded DataFrames plus explicit config
values (CLAUDE.md S4: no hidden global state), and returns a DataFrame of
flagged rows with a human-readable ``reason`` column citing the rule
(CLAUDE.md S5.1: no flag without an explainable reason).

``find_sla_breaches`` deliberately does not read the ``sla_breached`` column
that already exists on incidents.csv - it derives the breach from elapsed time
against the SLA hours looked up from reference_data.csv's SLA_RULE entries, so
the result is independently explainable rather than an echo of an existing
label.
"""

from __future__ import annotations

from datetime import datetime

import pandas as pd

STATUS_CLOSED_LIKE = ["CLOSED", "RESOLVED"]
STATUS_OPEN_LIKE = ["OPEN", "IN_PROGRESS", "ON_HOLD"]


def find_status_date_conflicts(incidents: pd.DataFrame) -> pd.DataFrame:
    """A closed/resolved incident must have a resolved_datetime, and an
    open/in-progress/on-hold incident must not. Either mismatch means the
    record is internally inconsistent and needs a human to fix it first.
    """
    resolved_missing = incidents["resolved_datetime"].isna()
    closed_like = incidents["incident_status"].isin(STATUS_CLOSED_LIKE)
    open_like = incidents["incident_status"].isin(STATUS_OPEN_LIKE)
    conflict_mask = (closed_like & resolved_missing) | (open_like & ~resolved_missing)

    flagged = incidents.loc[conflict_mask, ["incident_id"]].copy()
    flagged["rule_id"] = "INCIDENT-STATUS-DATE-CONFLICT"
    flagged["reason"] = (
        "incident_status and resolved_datetime presence are contradictory - "
        "record needs correction before SLA classification"
    )
    return flagged.reset_index(drop=True)


def find_slow_api_calls(api_logs: pd.DataFrame, threshold_ms: float) -> pd.DataFrame:
    """Flag API calls slower than ``threshold_ms``."""
    slow_mask = api_logs["response_time_ms"] > threshold_ms
    flagged = api_logs.loc[slow_mask, ["log_id"]].copy()
    flagged["rule_id"] = "SLOW-API-CALL"
    flagged["reason"] = f"response_time_ms exceeds {threshold_ms}ms"
    return flagged.reset_index(drop=True)


def find_5xx_api_failures(api_logs: pd.DataFrame, min_status: int) -> pd.DataFrame:
    """Flag API calls with a server-side (5xx) response code."""
    failure_mask = api_logs["response_code"] >= min_status
    flagged = api_logs.loc[failure_mask, ["log_id"]].copy()
    flagged["rule_id"] = "API-5XX-FAILURE"
    flagged["reason"] = f"response_code >= {min_status}"
    return flagged.reset_index(drop=True)


def _sla_hours_by_severity(reference_data: pd.DataFrame) -> dict[str, float]:
    sla_rows = reference_data.loc[reference_data["reference_type"] == "SLA_RULE"]
    return dict(zip(sla_rows["code"], sla_rows["attribute_1"].astype(float)))


def find_sla_breaches(
    incidents: pd.DataFrame,
    reference_data: pd.DataFrame,
    reporting_period_end: datetime,
) -> pd.DataFrame:
    """Flag incidents whose elapsed time exceeds the SLA hours for their
    severity, looked up from reference_data.csv's SLA_RULE entries.

    Elapsed time is resolved_datetime - reported_datetime for
    closed/resolved incidents, or reporting_period_end - reported_datetime
    for still-open ones. Incidents with a status/date conflict are excluded -
    their dates are already contradictory, so no elapsed time is meaningful;
    they are reported separately by ``find_status_date_conflicts`` for human
    correction instead.
    """
    conflict_ids = set(find_status_date_conflicts(incidents)["incident_id"])
    eligible = incidents.loc[~incidents["incident_id"].isin(conflict_ids)].copy()

    allowed_hours = eligible["severity"].map(_sla_hours_by_severity(reference_data))
    end_time = eligible["resolved_datetime"].fillna(reporting_period_end)
    elapsed_hours = (end_time - eligible["reported_datetime"]).dt.total_seconds() / 3600.0

    breached_mask = elapsed_hours > allowed_hours
    flagged = eligible.loc[breached_mask, ["incident_id"]].copy()
    flagged["reason"] = (
        "elapsed " + elapsed_hours.loc[breached_mask].round(1).astype(str)
        + "h exceeds the " + allowed_hours.loc[breached_mask].astype(str)
        + "h SLA for " + eligible.loc[breached_mask, "severity"]
    )
    flagged["rule_id"] = "INCIDENT-SLA-BREACH"
    return flagged.reset_index(drop=True)
