"""Business-rule data-quality checks (Lab 2).

Every function is pure, takes already-loaded DataFrames plus explicit config
values (CLAUDE.md S4: no hidden global state, thresholds passed explicitly), and
returns a DataFrame of flagged rows with a human-readable ``reason`` column citing
the rule ID - CLAUDE.md S5.1: no flag without an explainable reason.

Rule IDs follow the Lab 1 business-rule mapping
(lab_01_repository_exploration.md S4), sourced from
docs/01_Data_Dictionary_and_Ground_Truth.xlsx.
"""

from __future__ import annotations

from datetime import datetime

import pandas as pd


def find_duplicate_transactions(transactions: pd.DataFrame) -> pd.DataFrame:
    """BR: duplicate business keys. Flags every occurrence of a repeated
    ``transaction_id``, not just the 2nd and later ones.
    """
    duplicated_mask = transactions["transaction_id"].duplicated(keep=False)
    flagged = transactions.loc[duplicated_mask, ["transaction_id"]].copy()
    flagged["rule_id"] = "DUPLICATE-TXN-ID"
    flagged["reason"] = "transaction_id appears more than once in transactions.csv"
    return flagged.reset_index(drop=True)


def find_invalid_customer_relationships(
    transactions: pd.DataFrame, customers: pd.DataFrame
) -> pd.DataFrame:
    """BR-001: every transaction's customer_id must exist in customers.csv."""
    unknown_mask = ~transactions["customer_id"].isin(customers["customer_id"])
    flagged = transactions.loc[unknown_mask, ["transaction_id"]].copy()
    flagged["rule_id"] = "BR-001"
    flagged["reason"] = "transaction customer_id does not exist in customers.csv"
    return flagged.reset_index(drop=True)


def find_negative_amount_transactions(transactions: pd.DataFrame) -> pd.DataFrame:
    """BR-002: transaction_amount must be greater than zero."""
    negative_mask = transactions["transaction_amount"] < 0
    flagged = transactions.loc[negative_mask, ["transaction_id"]].copy()
    flagged["rule_id"] = "BR-002"
    flagged["reason"] = "transaction_amount is negative"
    return flagged.reset_index(drop=True)


def find_future_dated_transactions(
    transactions: pd.DataFrame, reporting_period_end: datetime
) -> pd.DataFrame:
    """BR-003: transaction_datetime must not be later than the reporting period."""
    future_mask = transactions["transaction_datetime"] > reporting_period_end
    flagged = transactions.loc[future_mask, ["transaction_id"]].copy()
    flagged["rule_id"] = "BR-003"
    flagged["reason"] = f"transaction_datetime is after reporting_period_end ({reporting_period_end})"
    return flagged.reset_index(drop=True)


def find_closed_account_transactions(
    transactions: pd.DataFrame, accounts: pd.DataFrame
) -> pd.DataFrame:
    """BR-004: successful transactions must not be processed on CLOSED accounts."""
    merged = transactions.merge(
        accounts[["account_id", "account_status"]], on="account_id", how="left"
    )
    closed_success_mask = (merged["account_status"] == "CLOSED") & (
        merged["transaction_status"] == "SUCCESS"
    )
    flagged = merged.loc[closed_success_mask, ["transaction_id"]].copy()
    flagged["rule_id"] = "BR-004"
    flagged["reason"] = "SUCCESS transaction on a CLOSED account"
    return flagged.reset_index(drop=True)


def find_invalid_currency_transactions(
    transactions: pd.DataFrame, valid_currencies: list[str]
) -> pd.DataFrame:
    """BR-006: currency must be one of the settlement rails' valid ISO codes."""
    invalid_mask = ~transactions["currency"].isin(valid_currencies)
    flagged = transactions.loc[invalid_mask, ["transaction_id"]].copy()
    flagged["rule_id"] = "BR-006"
    flagged["reason"] = "currency is not one of " + ", ".join(valid_currencies)
    return flagged.reset_index(drop=True)


def find_kyc_high_value_transactions(
    transactions: pd.DataFrame, customers: pd.DataFrame, threshold: float
) -> pd.DataFrame:
    """BR-005: high-value transfers from customers with non-passing KYC require
    escalation. Non-passing KYC is REJECTED or EXPIRED (VERIFIED and PENDING are
    not flagged - PENDING is an in-progress state, not a denial).
    """
    merged = transactions.merge(
        customers[["customer_id", "kyc_status"]], on="customer_id", how="left"
    )
    high_value_bad_kyc_mask = merged["kyc_status"].isin(["REJECTED", "EXPIRED"]) & (
        merged["transaction_amount"] > threshold
    )
    flagged = merged.loc[high_value_bad_kyc_mask, ["transaction_id"]].copy()
    flagged["rule_id"] = "BR-005"
    flagged["reason"] = (
        f"transaction_amount exceeds {threshold} for a customer with REJECTED/EXPIRED KYC"
    )
    return flagged.reset_index(drop=True)
