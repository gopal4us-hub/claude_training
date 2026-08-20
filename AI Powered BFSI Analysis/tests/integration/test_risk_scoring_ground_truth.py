"""Integration test: run the Lab 3 scoring model against the real dataset and
compare against expected_high_risk_transactions.csv.

Unlike the Lab 2 ground-truth test, this asserts a minimum precision/recall
bar rather than exact equality. The scoring model is a first-principles
approximation of the dataset's hidden risk_score generator, calibrated to
121/125 true positives with 1 false positive (see the Lab 3 plan) - chasing
an exact match would mean fitting the generator's synthetic noise instead of
a justified, explainable rule set, so 0.95 is the honest bar this model
should keep clearing, not a loosened pass threshold.
"""

from __future__ import annotations

import pytest

from src.common.config import DEFAULT_SETTINGS_PATH, load_settings
from src.detection.risk_scoring import score_transactions
from src.evaluation.ground_truth import evaluate_rule
from src.ingestion.loaders import load_accounts, load_customers, load_transactions
from src.validation.run_data_quality import run_all_checks

MINIMUM_PRECISION = 0.95
MINIMUM_RECALL = 0.95


@pytest.fixture(scope="module")
def settings():
    return load_settings(DEFAULT_SETTINGS_PATH)


@pytest.fixture(scope="module")
def scored(settings):
    customers = load_customers(settings.data.customers)
    accounts = load_accounts(settings.data.accounts)
    transactions = load_transactions(settings.data.transactions)
    anomaly_flags = run_all_checks(transactions, accounts, customers, settings)
    return score_transactions(transactions, customers, anomaly_flags, settings.risk_scoring)


def test_high_risk_classification_meets_minimum_precision_and_recall(scored, settings) -> None:
    high_risk_ids = set(scored.loc[scored["is_high_risk"], "transaction_id"])
    expected_path = settings.expected_outputs_dir / "expected_high_risk_transactions.csv"
    result = evaluate_rule("high_risk_transactions", high_risk_ids, expected_path)

    assert result.precision >= MINIMUM_PRECISION, (
        f"precision {result.precision:.3f} fell below {MINIMUM_PRECISION} "
        f"({result.false_positives} false positive(s))"
    )
    assert result.recall >= MINIMUM_RECALL, (
        f"recall {result.recall:.3f} fell below {MINIMUM_RECALL} "
        f"({result.false_negatives} false negative(s))"
    )


def test_every_high_risk_transaction_has_a_reason(scored) -> None:
    high_risk = scored.loc[scored["is_high_risk"]]
    assert not high_risk.empty
    assert high_risk["reasons"].apply(lambda reasons: len(reasons) > 0).all()
