"""Orchestrates every Lab 4 incident/API-log rule check over loaded datasets.

Keeps src.incidents.rules pure/unit-testable while this module owns wiring
rules together with the loaded DataFrames and config values.
"""

from __future__ import annotations

import pandas as pd

from src.common.config import Settings
from src.incidents import rules

# Maps each scorable rule's output name to the expected_outputs/*.csv file that
# scores it. All three id columns are ``incident_id`` or ``log_id``, not
# ``transaction_id`` - see src.evaluation.ground_truth.load_expected_ids.
EXPECTED_OUTPUT_FILES: dict[str, tuple[str, str]] = {
    "status_date_conflicts": ("status_date_conflict_incidents.csv", "incident_id"),
    "sla_breaches": ("sla_breached_incidents.csv", "incident_id"),
    "slow_api_calls": ("slow_api_logs_over_2000ms.csv", "log_id"),
    "api_5xx_failures": ("failed_api_logs_5xx.csv", "log_id"),
}


def run_all_checks(
    incidents: pd.DataFrame,
    api_logs: pd.DataFrame,
    reference_data: pd.DataFrame,
    settings: Settings,
) -> dict[str, pd.DataFrame]:
    """Run every Lab 4 rule and return {rule_output_name: flagged_rows}."""
    incident_settings = settings.incidents
    return {
        "status_date_conflicts": rules.find_status_date_conflicts(incidents),
        "sla_breaches": rules.find_sla_breaches(
            incidents, reference_data, settings.validation.reporting_period_end
        ),
        "slow_api_calls": rules.find_slow_api_calls(
            api_logs, incident_settings.slow_api_threshold_ms
        ),
        "api_5xx_failures": rules.find_5xx_api_failures(
            api_logs, incident_settings.http_5xx_min_status
        ),
    }
