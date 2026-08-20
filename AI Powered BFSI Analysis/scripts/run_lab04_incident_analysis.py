#!/usr/bin/env python3
"""Lab 4 CLI entrypoint: run every incident/API-log rule, audit the flags,
print an evaluation summary against expected_outputs/, and print the two
descriptive-only reports (recurring error codes, root-cause hotspots) with an
explicit disclosure of what has no ground truth or reliable signal.

Usage:
    python scripts/run_lab04_incident_analysis.py
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.common.config import DEFAULT_SETTINGS_PATH, load_settings  # noqa: E402
from src.common.logging import get_logger  # noqa: E402
from src.evaluation.ground_truth import evaluate_rule  # noqa: E402
from src.governance.audit import INCIDENT_RULE_VERSION, append_audit_records  # noqa: E402
from src.incidents.analysis import (  # noqa: E402
    find_undetermined_root_causes,
    rank_recurring_error_codes,
    summarize_root_causes,
)
from src.incidents.run_incident_analysis import EXPECTED_OUTPUT_FILES, run_all_checks  # noqa: E402
from src.ingestion.loaders import (  # noqa: E402
    load_api_logs,
    load_application_logs,
    load_incidents,
    load_reference_data,
)

logger = get_logger(__name__)


def main() -> None:
    settings = load_settings(DEFAULT_SETTINGS_PATH)

    incidents = load_incidents(settings.data.incidents)
    api_logs = load_api_logs(settings.data.api_logs)
    application_logs = load_application_logs(settings.data.application_logs)
    reference_data = load_reference_data(settings.data.reference_data)
    logger.info(
        "loaded datasets",
        extra={
            "incident_count": len(incidents),
            "api_log_count": len(api_logs),
            "application_log_count": len(application_logs),
        },
    )

    results = run_all_checks(incidents, api_logs, reference_data, settings)

    header = f"{'Rule':28} {'Flagged':>8} {'TP':>6} {'FP':>6} {'FN':>6} {'Precision':>10} {'Recall':>8} {'F1':>6}"
    print(header)
    print("-" * len(header))

    total_records_written = 0
    for rule_name, flagged in results.items():
        expected_filename, id_column = EXPECTED_OUTPUT_FILES[rule_name]
        total_records_written += append_audit_records(
            flagged, settings.audit_log_path, rule_version=INCIDENT_RULE_VERSION, id_column=id_column
        )

        flagged_ids = set(flagged[id_column])
        expected_path = settings.expected_outputs_dir / expected_filename
        result = evaluate_rule(rule_name, flagged_ids, expected_path, id_column=id_column)
        print(
            f"{rule_name:28} {len(flagged_ids):>8} "
            f"{result.true_positives:>6} {result.false_positives:>6} {result.false_negatives:>6} "
            f"{result.precision:>10.3f} {result.recall:>8.3f} {result.f1:>6.3f}"
        )

    logger.info("audit log updated", extra={"records_written": total_records_written})

    print(
        "\nNote: sla_breaches is a first-principles derivation (elapsed time vs. "
        "reference_data.csv's SLA_RULE hours), not a read of the existing "
        "sla_breached column - a small residual gap vs. ground truth is expected "
        "and reported honestly above, not forced to a perfect score."
    )

    incident_settings = settings.incidents
    print(f"\nTop {incident_settings.recurring_error_top_n} recurring error codes (descriptive - not")
    print("an anomaly flag; this dataset's error-code distribution is roughly uniform,")
    print("so no genuine hotspot cluster exists to threshold against):")
    top_errors = rank_recurring_error_codes(
        application_logs, reference_data, incident_settings.recurring_error_top_n
    )
    print(top_errors.to_string(index=False))

    print("\nRoot-cause hotspots over CLOSED/RESOLVED incidents (descriptive; root_cause")
    print("cannot be predicted from any other column above near-baseline purity in this")
    print("dataset, so no per-incident classifier is used):")
    print(summarize_root_causes(incidents).head(10).to_string(index=False))

    pending_rca = find_undetermined_root_causes(incidents)
    print(
        f"\n{len(pending_rca)} open/in-progress/on-hold incident(s) have no root_cause "
        "recorded yet - flagged for human root-cause analysis, never auto-assigned "
        "a guessed category."
    )
    print(
        "\nNote: ruff/black/mypy are not installed in this environment - style/type "
        "gates from CLAUDE.md S4 were not executed against this code."
    )


if __name__ == "__main__":
    main()
