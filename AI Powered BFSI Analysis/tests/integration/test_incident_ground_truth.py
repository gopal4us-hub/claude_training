"""Integration test: run every Lab 4 rule against the real dataset and check
against expected_outputs/ ground truth.

status_date_conflicts / slow_api_calls / api_5xx_failures are exact rules -
asserted as an exact set match, the same way Lab 2's rules are.

sla_breaches is a first-principles derivation (elapsed time vs.
reference_data.csv's SLA_RULE hours), not a read of the existing
sla_breached column - a minimum precision/recall bar is asserted instead of
exact equality, mirroring Lab 3's ground-truth test, because forcing an exact
match would mean fitting the incidents that have a genuine status/date
conflict or boundary-jitter timestamp rather than shipping a justified,
explainable rule (see the Lab 4 plan: TP=7886, FP=3, FN=44 measured).
"""

from __future__ import annotations

import pytest

from src.common.config import DEFAULT_SETTINGS_PATH, load_settings
from src.evaluation.ground_truth import evaluate_rule, load_expected_ids
from src.incidents.run_incident_analysis import EXPECTED_OUTPUT_FILES, run_all_checks
from src.ingestion.loaders import load_api_logs, load_incidents, load_reference_data

EXACT_MATCH_RULES = ["status_date_conflicts", "slow_api_calls", "api_5xx_failures"]

MINIMUM_PRECISION = 0.99
MINIMUM_RECALL = 0.99


@pytest.fixture(scope="module")
def settings():
    return load_settings(DEFAULT_SETTINGS_PATH)


@pytest.fixture(scope="module")
def results(settings):
    incidents = load_incidents(settings.data.incidents)
    api_logs = load_api_logs(settings.data.api_logs)
    reference_data = load_reference_data(settings.data.reference_data)
    return run_all_checks(incidents, api_logs, reference_data, settings)


@pytest.mark.parametrize("rule_name", EXACT_MATCH_RULES)
def test_exact_rule_matches_ground_truth_exactly(rule_name, results, settings) -> None:
    expected_filename, id_column = EXPECTED_OUTPUT_FILES[rule_name]
    flagged_ids = set(results[rule_name][id_column])
    expected_ids = load_expected_ids(
        settings.expected_outputs_dir / expected_filename, id_column=id_column
    )
    missing = expected_ids - flagged_ids
    extra = flagged_ids - expected_ids
    assert not missing, f"{rule_name}: missed {len(missing)} expected id(s), e.g. {sorted(missing)[:5]}"
    assert not extra, f"{rule_name}: {len(extra)} unexpected false positive(s), e.g. {sorted(extra)[:5]}"


def test_sla_breaches_meets_minimum_precision_and_recall(results, settings) -> None:
    expected_filename, id_column = EXPECTED_OUTPUT_FILES["sla_breaches"]
    flagged_ids = set(results["sla_breaches"][id_column])
    expected_path = settings.expected_outputs_dir / expected_filename
    result = evaluate_rule("sla_breaches", flagged_ids, expected_path, id_column=id_column)

    assert result.precision >= MINIMUM_PRECISION, (
        f"precision {result.precision:.4f} fell below {MINIMUM_PRECISION} "
        f"({result.false_positives} false positive(s))"
    )
    assert result.recall >= MINIMUM_RECALL, (
        f"recall {result.recall:.4f} fell below {MINIMUM_RECALL} "
        f"({result.false_negatives} false negative(s))"
    )
