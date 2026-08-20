"""Orchestrates every Lab 2 business-rule check over a loaded dataset.

Keeps src.validation.business_rules pure/unit-testable while this module owns
wiring rules together with the loaded DataFrames and config values.
"""

from __future__ import annotations

import pandas as pd

from src.common.config import Settings
from src.validation import business_rules as rules

# Maps each rule's output name to the expected_outputs/*.csv file that scores it,
# where one exists. Bonus rules without a matching CSV are still run and audited.
EXPECTED_OUTPUT_FILES: dict[str, str] = {
    "duplicate_transactions": "duplicate_transaction_ids.csv",
    "invalid_customer_relationships": "invalid_customer_relationship_transactions.csv",
    "negative_amount_transactions": "negative_amount_transactions.csv",
    "future_dated_transactions": "future_dated_transactions.csv",
    "closed_account_transactions": "closed_account_transactions.csv",
    "invalid_currency_transactions": "invalid_currency_transactions.csv",
    "kyc_high_value_transactions": "kyc_high_value_transactions.csv",
}


def run_all_checks(
    transactions: pd.DataFrame,
    accounts: pd.DataFrame,
    customers: pd.DataFrame,
    settings: Settings,
) -> dict[str, pd.DataFrame]:
    """Run every Lab 2 rule and return {rule_output_name: flagged_rows}."""
    validation_settings = settings.validation
    return {
        "duplicate_transactions": rules.find_duplicate_transactions(transactions),
        "invalid_customer_relationships": rules.find_invalid_customer_relationships(
            transactions, customers
        ),
        "negative_amount_transactions": rules.find_negative_amount_transactions(transactions),
        "future_dated_transactions": rules.find_future_dated_transactions(
            transactions, validation_settings.reporting_period_end
        ),
        "closed_account_transactions": rules.find_closed_account_transactions(
            transactions, accounts
        ),
        "invalid_currency_transactions": rules.find_invalid_currency_transactions(
            transactions, validation_settings.valid_currencies
        ),
        "kyc_high_value_transactions": rules.find_kyc_high_value_transactions(
            transactions, customers, validation_settings.kyc_high_value_threshold
        ),
    }
