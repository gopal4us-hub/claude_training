"""Unit tests for src.dashboard.data against the real dataset/settings -
confirms the dashboard's wiring functions return the expected shapes and
that load_evaluation_results never invents a rule name absent from the
source EXPECTED_OUTPUT_FILES maps it reads from."""

from __future__ import annotations

from src.common.config import DEFAULT_SETTINGS_PATH, load_settings
from src.dashboard.data import (
    load_evaluation_results,
    load_lab02_data_quality_flags,
    load_lab03_risk_scores,
    load_lab04_incident_flags,
    load_lab05_quality_flags,
)
from src.incidents.run_incident_analysis import EXPECTED_OUTPUT_FILES as INCIDENT_EXPECTED_FILES
from src.quality.run_quality_checks import EXPECTED_OUTPUT_FILES as QUALITY_EXPECTED_FILES
from src.validation.run_data_quality import EXPECTED_OUTPUT_FILES as VALIDATION_EXPECTED_FILES


def test_load_lab02_data_quality_flags_returns_every_validation_rule() -> None:
    settings = load_settings(DEFAULT_SETTINGS_PATH)
    flags = load_lab02_data_quality_flags(settings)
    assert set(flags.keys()) == set(VALIDATION_EXPECTED_FILES.keys())


def test_load_lab03_risk_scores_returns_the_expected_columns() -> None:
    settings = load_settings(DEFAULT_SETTINGS_PATH)
    scored = load_lab03_risk_scores(settings)
    assert set(scored.columns) == {"transaction_id", "risk_score", "is_high_risk", "reasons"}


def test_load_lab04_incident_flags_returns_every_incident_rule() -> None:
    settings = load_settings(DEFAULT_SETTINGS_PATH)
    flags = load_lab04_incident_flags(settings)
    assert set(flags.keys()) == set(INCIDENT_EXPECTED_FILES.keys())


def test_load_lab05_quality_flags_returns_every_quality_rule() -> None:
    settings = load_settings(DEFAULT_SETTINGS_PATH)
    flags = load_lab05_quality_flags(settings)
    assert set(flags.keys()) == set(QUALITY_EXPECTED_FILES.keys())


def test_load_evaluation_results_covers_exactly_the_rules_with_ground_truth() -> None:
    settings = load_settings(DEFAULT_SETTINGS_PATH)
    results = load_evaluation_results(settings)
    expected_rule_names = (
        set(VALIDATION_EXPECTED_FILES.keys())
        | {"high_risk_transactions"}
        | set(INCIDENT_EXPECTED_FILES.keys())
        | set(QUALITY_EXPECTED_FILES.keys())
    )
    assert {result.rule_name for result in results} == expected_rule_names


def test_load_evaluation_results_never_reports_zero_flagged_for_high_risk() -> None:
    settings = load_settings(DEFAULT_SETTINGS_PATH)
    results = load_evaluation_results(settings)
    high_risk_result = next(r for r in results if r.rule_name == "high_risk_transactions")
    assert high_risk_result.true_positives + high_risk_result.false_positives > 0
