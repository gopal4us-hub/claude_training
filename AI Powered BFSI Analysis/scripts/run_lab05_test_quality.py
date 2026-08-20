#!/usr/bin/env python3
"""Lab 5 CLI entrypoint: run the failed-test-case rule, audit the flags,
print an evaluation summary against expected_outputs/, and print the
descriptive-only failure-hotspot report with an explicit disclosure that
the failure-rate distribution has no genuine hotspot cluster.

Usage:
    python scripts/run_lab05_test_quality.py
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.common.config import DEFAULT_SETTINGS_PATH, load_settings  # noqa: E402
from src.common.logging import get_logger  # noqa: E402
from src.evaluation.ground_truth import evaluate_rule  # noqa: E402
from src.governance.audit import QUALITY_RULE_VERSION, append_audit_records  # noqa: E402
from src.ingestion.loaders import load_test_cases  # noqa: E402
from src.quality.analysis import rank_failure_hotspots  # noqa: E402
from src.quality.run_quality_checks import EXPECTED_OUTPUT_FILES, run_all_checks  # noqa: E402

logger = get_logger(__name__)


def main() -> None:
    settings = load_settings(DEFAULT_SETTINGS_PATH)

    test_cases = load_test_cases(settings.data.test_cases)
    logger.info("loaded datasets", extra={"test_case_count": len(test_cases)})

    results = run_all_checks(test_cases)

    header = f"{'Rule':22} {'Flagged':>8} {'TP':>6} {'FP':>6} {'FN':>6} {'Precision':>10} {'Recall':>8} {'F1':>6}"
    print(header)
    print("-" * len(header))

    total_records_written = 0
    for rule_name, flagged in results.items():
        expected_filename, id_column = EXPECTED_OUTPUT_FILES[rule_name]
        total_records_written += append_audit_records(
            flagged, settings.audit_log_path, rule_version=QUALITY_RULE_VERSION, id_column=id_column
        )

        flagged_ids = set(flagged[id_column])
        expected_path = settings.expected_outputs_dir / expected_filename
        result = evaluate_rule(rule_name, flagged_ids, expected_path, id_column=id_column)
        print(
            f"{rule_name:22} {len(flagged_ids):>8} "
            f"{result.true_positives:>6} {result.false_positives:>6} {result.false_negatives:>6} "
            f"{result.precision:>10.3f} {result.recall:>8.3f} {result.f1:>6.3f}"
        )

    logger.info("audit log updated", extra={"records_written": total_records_written})

    quality_settings = settings.quality
    print(
        f"\nTop {quality_settings.hotspot_top_n} failure hotspots by (test_module, test_type) "
        "(descriptive - not an anomaly flag; this dataset's failure-rate distribution is"
    )
    print("roughly uniform (9.7%-16.5% across module/type/priority), so no genuine hotspot")
    print("cluster exists to threshold against):")
    print(
        rank_failure_hotspots(test_cases, quality_settings.hotspot_top_n).to_string(index=False)
    )

    print(
        "\nNote: ruff/black/mypy are not installed in this environment - style/type "
        "gates from CLAUDE.md S4 were not executed against this code."
    )


if __name__ == "__main__":
    main()
