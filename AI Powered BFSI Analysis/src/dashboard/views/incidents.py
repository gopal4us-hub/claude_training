"""Lab 4 incident/API-log tab: scored rule flags plus the two descriptive-
only reports, captioned exactly as descriptive (not anomaly flags) so the
dashboard never implies a threshold that doesn't exist - same disclosure the
Lab 4 CLI script prints."""

from __future__ import annotations

import streamlit as st

from src.common.config import Settings
from src.dashboard.data import (
    load_application_log_frame,
    load_incident_frame,
    load_lab04_incident_flags,
    load_reference_data_frame,
)
from src.incidents.analysis import (
    find_undetermined_root_causes,
    rank_recurring_error_codes,
    summarize_root_causes,
)

RULE_DESCRIPTIONS: dict[str, str] = {
    "status_date_conflicts": "Incident status/date fields are internally inconsistent (e.g. resolved_at before opened_at).",
    "sla_breaches": "Elapsed resolution time exceeds the SLA hours for the incident's severity (reference_data.csv SLA_RULE) - derived independently, not read from a pre-existing flag column.",
    "slow_api_calls": "response_time_ms above the configured slow-API threshold.",
    "api_5xx_failures": "response_code at/above the configured server-error threshold.",
}


def render(settings: Settings) -> None:
    flags = load_lab04_incident_flags(settings)
    st.subheader("Scored rule flags")
    for rule_name, flagged in flags.items():
        with st.expander(f"{rule_name} — {len(flagged)} flagged", expanded=False):
            st.caption(RULE_DESCRIPTIONS.get(rule_name, ""))
            st.dataframe(flagged, width="stretch", hide_index=True)

    st.divider()
    st.subheader("Descriptive-only reports (no ground truth, no anomaly threshold)")
    st.caption(
        "These two reports are plain frequency/aggregate rankings, not anomaly "
        "flags: the underlying distributions in this dataset are roughly "
        "uniform, so there is no genuine hotspot cluster to threshold against "
        "(same disclosure the Lab 4 CLI script prints)."
    )

    application_logs = load_application_log_frame(settings)
    reference_data = load_reference_data_frame(settings)
    st.write(f"Top {settings.incidents.recurring_error_top_n} recurring error codes:")
    st.dataframe(
        rank_recurring_error_codes(
            application_logs, reference_data, settings.incidents.recurring_error_top_n
        ),
        width="stretch",
        hide_index=True,
    )

    incidents = load_incident_frame(settings)
    st.write("Root-cause breakdown over CLOSED/RESOLVED incidents:")
    st.dataframe(summarize_root_causes(incidents).head(10), width="stretch", hide_index=True)

    pending_rca = find_undetermined_root_causes(incidents)
    st.write(
        f"{len(pending_rca)} open/in-progress/on-hold incident(s) have no root_cause "
        "recorded yet - pending human root-cause analysis, never auto-assigned."
    )
