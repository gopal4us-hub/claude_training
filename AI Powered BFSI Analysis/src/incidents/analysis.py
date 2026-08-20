"""Descriptive incident/log analysis (Lab 4) - explicitly *not* anomaly
detection and *not* scored against a ground-truth file, because neither
exists for these two questions and, on inspection, neither has a genuine
statistical signal to threshold against:

- Recurring error codes: (application_module, error_code) counts in
  application_logs.csv are roughly uniform (no real hotspot cluster), so this
  is reported as a plain frequency ranking, not flagged as "anomalous".
- Root causes: root_cause is null for 100% of open incidents and populated
  for 100% of closed/resolved ones - it cannot be predicted from any other
  column above a near-baseline purity in this dataset. Rather than ship a
  fabricated per-incident guess (CLAUDE.md S5.1/S8: no black-box outputs,
  never fabricate results), this module aggregates root_cause over the
  closed/resolved population only, and separately lists open incidents as
  pending human root-cause analysis.
"""

from __future__ import annotations

import pandas as pd

from src.incidents.rules import STATUS_CLOSED_LIKE


def rank_recurring_error_codes(
    application_logs: pd.DataFrame, reference_data: pd.DataFrame, top_n: int
) -> pd.DataFrame:
    """Most frequent (application_module, error_code) combinations, joined to
    their human-readable description from reference_data.csv's ERROR_CODE
    entries. Descriptive frequency ranking, not a significance/anomaly test.
    """
    with_errors = application_logs.loc[application_logs["error_code"].notna()]
    counts = (
        with_errors.groupby(["application_module", "error_code"])
        .size()
        .reset_index(name="occurrence_count")
    )
    error_descriptions = reference_data.loc[
        reference_data["reference_type"] == "ERROR_CODE", ["code", "description"]
    ].rename(columns={"code": "error_code", "description": "error_description"})
    ranked = counts.merge(error_descriptions, on="error_code", how="left")
    return ranked.sort_values("occurrence_count", ascending=False).head(top_n).reset_index(
        drop=True
    )


def summarize_root_causes(incidents: pd.DataFrame) -> pd.DataFrame:
    """Root-cause counts by (application_module, assigned_team, root_cause),
    over closed/resolved incidents only - root_cause is not recorded for
    incidents still open.
    """
    closed = incidents.loc[incidents["incident_status"].isin(STATUS_CLOSED_LIKE)]
    summary = (
        closed.groupby(["application_module", "assigned_team", "root_cause"])
        .size()
        .reset_index(name="incident_count")
    )
    return summary.sort_values("incident_count", ascending=False).reset_index(drop=True)


def find_undetermined_root_causes(incidents: pd.DataFrame) -> pd.DataFrame:
    """Open/in-progress/on-hold incidents lacking a root_cause - returned for
    human root-cause analysis, never assigned a guessed category.
    """
    undetermined_mask = incidents["root_cause"].isna()
    flagged = incidents.loc[undetermined_mask, ["incident_id"]].copy()
    flagged["reason"] = "root cause not yet determined - open incident, needs human investigation"
    return flagged.reset_index(drop=True)
