"""Cached data-loading/wiring for the Streamlit dashboard.

Every function here reuses an already-tested pipeline function from
src.validation / src.detection / src.incidents / src.quality / src.evaluation
rather than re-deriving any rule - the dashboard is a read-only view over the
same logic the Lab 2-6 CLI scripts and API already run. Results are cached
with st.cache_data so opening a tab or moving a slider doesn't re-run the
full detection pipeline on every Streamlit rerun.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.common.config import Settings
from src.detection.risk_scoring import score_transactions
from src.evaluation.ground_truth import EvaluationResult, evaluate_rule
from src.incidents.run_incident_analysis import EXPECTED_OUTPUT_FILES as INCIDENT_EXPECTED_FILES
from src.incidents.run_incident_analysis import run_all_checks as run_incident_checks
from src.ingestion.loaders import (
    load_accounts,
    load_api_logs,
    load_application_logs,
    load_customers,
    load_incidents,
    load_reference_data,
    load_test_cases,
    load_transactions,
)
from src.quality.run_quality_checks import EXPECTED_OUTPUT_FILES as QUALITY_EXPECTED_FILES
from src.quality.run_quality_checks import run_all_checks as run_quality_checks
from src.validation.run_data_quality import EXPECTED_OUTPUT_FILES as VALIDATION_EXPECTED_FILES
from src.validation.run_data_quality import run_all_checks as run_validation_checks


@st.cache_data(show_spinner="Loading customers/accounts/transactions...")
def load_core_datasets(settings: Settings) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    customers = load_customers(settings.data.customers)
    accounts = load_accounts(settings.data.accounts)
    transactions = load_transactions(settings.data.transactions)
    return customers, accounts, transactions


@st.cache_data(show_spinner="Running Lab 2 data-quality checks...")
def load_lab02_data_quality_flags(settings: Settings) -> dict[str, pd.DataFrame]:
    customers, accounts, transactions = load_core_datasets(settings)
    return run_validation_checks(transactions, accounts, customers, settings)


@st.cache_data(show_spinner="Scoring transactions (Lab 3)...")
def load_lab03_risk_scores(settings: Settings) -> pd.DataFrame:
    customers, _accounts, transactions = load_core_datasets(settings)
    anomaly_flags = load_lab02_data_quality_flags(settings)
    return score_transactions(transactions, customers, anomaly_flags, settings.risk_scoring)


@st.cache_data(show_spinner="Running Lab 4 incident/API checks...")
def load_lab04_incident_flags(settings: Settings) -> dict[str, pd.DataFrame]:
    incidents = load_incidents(settings.data.incidents)
    api_logs = load_api_logs(settings.data.api_logs)
    reference_data = load_reference_data(settings.data.reference_data)
    return run_incident_checks(incidents, api_logs, reference_data, settings)


@st.cache_data(show_spinner="Loading application logs...")
def load_application_log_frame(settings: Settings) -> pd.DataFrame:
    return load_application_logs(settings.data.application_logs)


@st.cache_data(show_spinner="Loading incidents...")
def load_incident_frame(settings: Settings) -> pd.DataFrame:
    return load_incidents(settings.data.incidents)


@st.cache_data(show_spinner="Loading reference data...")
def load_reference_data_frame(settings: Settings) -> pd.DataFrame:
    return load_reference_data(settings.data.reference_data)


@st.cache_data(show_spinner="Running Lab 5 test-quality checks...")
def load_lab05_quality_flags(settings: Settings) -> dict[str, pd.DataFrame]:
    test_cases = load_test_cases(settings.data.test_cases)
    return run_quality_checks(test_cases)


@st.cache_data(show_spinner="Loading test cases...")
def load_test_case_frame(settings: Settings) -> pd.DataFrame:
    return load_test_cases(settings.data.test_cases)


@st.cache_data(show_spinner="Scoring detection quality against ground truth...")
def load_evaluation_results(settings: Settings) -> list[EvaluationResult]:
    """Evaluate every rule that has a matching expected_outputs/*.csv file.

    Mirrors exactly what scripts/run_lab0{2,3,4,5}_*.py already print - no
    metric here is computed or displayed unless it is scored against a real
    ground-truth file (CLAUDE.md S5.5: never fabricate an evaluation result).
    """
    results: list[EvaluationResult] = []

    validation_flags = load_lab02_data_quality_flags(settings)
    for rule_name, expected_filename in VALIDATION_EXPECTED_FILES.items():
        flagged_ids = set(validation_flags[rule_name]["transaction_id"])
        expected_path = settings.expected_outputs_dir / expected_filename
        results.append(evaluate_rule(rule_name, flagged_ids, expected_path))

    risk_scores = load_lab03_risk_scores(settings)
    high_risk_ids = set(risk_scores.loc[risk_scores["is_high_risk"], "transaction_id"])
    expected_high_risk_path = settings.expected_outputs_dir / "expected_high_risk_transactions.csv"
    results.append(evaluate_rule("high_risk_transactions", high_risk_ids, expected_high_risk_path))

    incident_flags = load_lab04_incident_flags(settings)
    for rule_name, (expected_filename, id_column) in INCIDENT_EXPECTED_FILES.items():
        flagged_ids = set(incident_flags[rule_name][id_column])
        expected_path = settings.expected_outputs_dir / expected_filename
        results.append(
            evaluate_rule(rule_name, flagged_ids, expected_path, id_column=id_column)
        )

    quality_flags = load_lab05_quality_flags(settings)
    for rule_name, (expected_filename, id_column) in QUALITY_EXPECTED_FILES.items():
        flagged_ids = set(quality_flags[rule_name][id_column])
        expected_path = settings.expected_outputs_dir / expected_filename
        results.append(
            evaluate_rule(rule_name, flagged_ids, expected_path, id_column=id_column)
        )

    return results
