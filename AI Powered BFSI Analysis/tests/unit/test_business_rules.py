"""Unit tests for src.validation.business_rules using small handcrafted fixtures
covering the clean case, the dirty case, and boundary edge cases per rule.
"""

from __future__ import annotations

from datetime import datetime

import pandas as pd
import pytest

from src.validation import business_rules as rules


def _flagged_ids(flagged: pd.DataFrame) -> set[str]:
    return set(flagged["transaction_id"])


class TestFindDuplicateTransactions:
    def test_flags_all_occurrences_of_a_repeated_id(self) -> None:
        transactions = pd.DataFrame({"transaction_id": ["T1", "T1", "T2", "T3", "T1"]})
        flagged = rules.find_duplicate_transactions(transactions)
        assert _flagged_ids(flagged) == {"T1"}
        assert len(flagged) == 3  # all three occurrences, not just the extras

    def test_no_duplicates_flags_nothing(self) -> None:
        transactions = pd.DataFrame({"transaction_id": ["T1", "T2", "T3"]})
        flagged = rules.find_duplicate_transactions(transactions)
        assert flagged.empty


class TestFindInvalidCustomerRelationships:
    def test_flags_unknown_customer_id(self) -> None:
        transactions = pd.DataFrame(
            {"transaction_id": ["T1", "T2"], "customer_id": ["C1", "C_UNKNOWN"]}
        )
        customers = pd.DataFrame({"customer_id": ["C1"], "kyc_status": ["VERIFIED"]})
        flagged = rules.find_invalid_customer_relationships(transactions, customers)
        assert _flagged_ids(flagged) == {"T2"}

    def test_known_customer_id_is_clean(self) -> None:
        transactions = pd.DataFrame({"transaction_id": ["T1"], "customer_id": ["C1"]})
        customers = pd.DataFrame({"customer_id": ["C1"], "kyc_status": ["VERIFIED"]})
        assert rules.find_invalid_customer_relationships(transactions, customers).empty


class TestFindNegativeAmountTransactions:
    @pytest.mark.parametrize(
        ("amount", "expect_flagged"),
        [(-0.01, True), (-100.0, True), (0.0, False), (100.0, False)],
    )
    def test_boundary_at_zero(self, amount: float, expect_flagged: bool) -> None:
        transactions = pd.DataFrame({"transaction_id": ["T1"], "transaction_amount": [amount]})
        flagged = rules.find_negative_amount_transactions(transactions)
        assert flagged.empty != expect_flagged


class TestFindFutureDatedTransactions:
    def test_boundary_exactly_at_cutoff_is_not_future(self) -> None:
        cutoff = datetime(2026, 8, 5)
        transactions = pd.DataFrame(
            {"transaction_id": ["T1"], "transaction_datetime": [pd.Timestamp(cutoff)]}
        )
        flagged = rules.find_future_dated_transactions(transactions, cutoff)
        assert flagged.empty

    def test_one_second_after_cutoff_is_future(self) -> None:
        cutoff = datetime(2026, 8, 5)
        transactions = pd.DataFrame(
            {
                "transaction_id": ["T1"],
                "transaction_datetime": [pd.Timestamp(cutoff) + pd.Timedelta(seconds=1)],
            }
        )
        flagged = rules.find_future_dated_transactions(transactions, cutoff)
        assert _flagged_ids(flagged) == {"T1"}


class TestFindClosedAccountTransactions:
    def test_flags_only_success_on_closed_account(self) -> None:
        transactions = pd.DataFrame(
            {
                "transaction_id": ["T1", "T2", "T3"],
                "account_id": ["A1", "A1", "A2"],
                "transaction_status": ["SUCCESS", "FAILED", "SUCCESS"],
            }
        )
        accounts = pd.DataFrame({"account_id": ["A1", "A2"], "account_status": ["CLOSED", "ACTIVE"]})
        flagged = rules.find_closed_account_transactions(transactions, accounts)
        # T2 is FAILED on a closed account (excluded); T3 is SUCCESS on an active account (excluded)
        assert _flagged_ids(flagged) == {"T1"}


class TestFindInvalidCurrencyTransactions:
    def test_flags_unknown_currency_codes(self) -> None:
        transactions = pd.DataFrame(
            {"transaction_id": ["T1", "T2", "T3"], "currency": ["INR", "XXX", "inr"]}
        )
        flagged = rules.find_invalid_currency_transactions(transactions, ["INR", "USD", "EUR", "GBP"])
        # lowercase "inr" is a distinct, invalid code - currency matching is case-sensitive
        assert _flagged_ids(flagged) == {"T2", "T3"}


class TestFindKycHighValueTransactions:
    def test_flags_only_bad_kyc_above_threshold(self) -> None:
        transactions = pd.DataFrame(
            {
                "transaction_id": ["T1", "T2", "T3", "T4"],
                "customer_id": ["C1", "C1", "C2", "C3"],
                "transaction_amount": [250_000, 50_000, 250_000, 250_000],
            }
        )
        customers = pd.DataFrame(
            {"customer_id": ["C1", "C2", "C3"], "kyc_status": ["REJECTED", "VERIFIED", "PENDING"]}
        )
        flagged = rules.find_kyc_high_value_transactions(transactions, customers, threshold=200_000)
        # T2 is below threshold; T3/T4 have acceptable KYC states
        assert _flagged_ids(flagged) == {"T1"}

    def test_exactly_at_threshold_is_not_flagged(self) -> None:
        transactions = pd.DataFrame(
            {"transaction_id": ["T1"], "customer_id": ["C1"], "transaction_amount": [200_000]}
        )
        customers = pd.DataFrame({"customer_id": ["C1"], "kyc_status": ["REJECTED"]})
        flagged = rules.find_kyc_high_value_transactions(transactions, customers, threshold=200_000)
        assert flagged.empty
