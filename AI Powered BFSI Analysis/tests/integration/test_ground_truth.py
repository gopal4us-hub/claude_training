"""Integration test: run every Lab 2 rule against the real dataset and assert the
flagged transaction_id set exactly matches expected_outputs/ ground truth.

This is what proves the rules are correct against the provided answer files, not
just internally consistent (CLAUDE.md S5.5 / S4 - "validate output against
ground-truth files").
"""

from __future__ import annotations

import pytest

from src.common.config import DEFAULT_SETTINGS_PATH, load_settings
from src.evaluation.ground_truth import load_expected_ids
from src.ingestion.loaders import load_accounts, load_customers, load_transactions
from src.validation.run_data_quality import EXPECTED_OUTPUT_FILES, run_all_checks


@pytest.fixture(scope="module")
def settings():
    return load_settings(DEFAULT_SETTINGS_PATH)


@pytest.fixture(scope="module")
def results(settings):
    customers = load_customers(settings.data.customers)
    accounts = load_accounts(settings.data.accounts)
    transactions = load_transactions(settings.data.transactions)
    return run_all_checks(transactions, accounts, customers, settings)


@pytest.mark.parametrize("rule_name", list(EXPECTED_OUTPUT_FILES))
def test_rule_matches_ground_truth_exactly(rule_name, results, settings) -> None:
    flagged_ids = set(results[rule_name]["transaction_id"])
    expected_ids = load_expected_ids(
        settings.expected_outputs_dir / EXPECTED_OUTPUT_FILES[rule_name]
    )
    missing = expected_ids - flagged_ids
    extra = flagged_ids - expected_ids
    assert not missing, f"{rule_name}: missed {len(missing)} expected id(s), e.g. {sorted(missing)[:5]}"
    assert not extra, f"{rule_name}: {len(extra)} unexpected false positive(s), e.g. {sorted(extra)[:5]}"
