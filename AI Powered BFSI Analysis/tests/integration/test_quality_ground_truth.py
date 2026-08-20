"""Integration test: run the Lab 5 failed-test-case rule against the real
dataset and check for an exact match against expected_outputs/.

execution_status == "FAIL" is the actual recorded outcome of the test run,
not a derived/first-principles rule, so an exact match (not a minimum
precision/recall bar) is the correct bar here - same treatment as Lab 4's
exact rules.
"""

from __future__ import annotations

from src.common.config import DEFAULT_SETTINGS_PATH, load_settings
from src.evaluation.ground_truth import load_expected_ids
from src.ingestion.loaders import load_test_cases
from src.quality.run_quality_checks import EXPECTED_OUTPUT_FILES, run_all_checks


def test_failed_test_cases_matches_ground_truth_exactly() -> None:
    settings = load_settings(DEFAULT_SETTINGS_PATH)
    test_cases = load_test_cases(settings.data.test_cases)
    results = run_all_checks(test_cases)

    expected_filename, id_column = EXPECTED_OUTPUT_FILES["failed_test_cases"]
    flagged_ids = set(results["failed_test_cases"][id_column])
    expected_ids = load_expected_ids(
        settings.expected_outputs_dir / expected_filename, id_column=id_column
    )

    missing = expected_ids - flagged_ids
    extra = flagged_ids - expected_ids
    assert not missing, f"missed {len(missing)} expected id(s), e.g. {sorted(missing)[:5]}"
    assert not extra, f"{len(extra)} unexpected false positive(s), e.g. {sorted(extra)[:5]}"
