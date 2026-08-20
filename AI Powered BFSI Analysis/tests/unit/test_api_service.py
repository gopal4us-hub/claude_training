"""Unit tests for src.api.service (build_enriched_high_risk_frame, paginate)."""

from __future__ import annotations

import pandas as pd
import pytest

from src.api.service import build_enriched_high_risk_frame, paginate
from src.common.config import RiskScoringSettings

EMPTY_ANOMALY_FLAG_NAMES = (
    "invalid_customer_relationships",
    "duplicate_transactions",
    "negative_amount_transactions",
    "future_dated_transactions",
    "invalid_currency_transactions",
    "closed_account_transactions",
    "kyc_high_value_transactions",
)


@pytest.fixture()
def risk_settings() -> RiskScoringSettings:
    return RiskScoringSettings(
        risk_category_points={"HIGH": 60, "LOW": 0},
        kyc_status_points={"FLAGGED": 20, "VERIFIED": 0},
        anomaly_flag_weight=0,
        closed_account_activity_weight=0,
        large_amount_threshold=1_000_000,
        large_amount_weight=0,
        kyc_high_value_weight=0,
        cross_location_weight=0,
        digital_channel_weight=0,
        digital_channels=[],
        high_risk_threshold=50,
    )


@pytest.fixture()
def transactions() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "transaction_id": ["TX1", "TX2"],
            "account_id": ["ACC000008777", "ACC000009999"],
            "customer_id": ["CUST1", "CUST2"],
            "transaction_amount": [500_000, 100],
            "source_location": ["Mumbai", "Delhi"],
            "destination_location": ["Mumbai", "Delhi"],
            "transaction_channel": ["ATM", "ATM"],
        }
    )


@pytest.fixture()
def accounts() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "account_id": ["ACC000008777", "ACC000009999"],
            "account_status": ["CLOSED", "ACTIVE"],
            "account_type": ["SAVINGS", "CURRENT"],
        }
    )


@pytest.fixture()
def customers() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "customer_id": ["CUST1", "CUST2"],
            "risk_category": ["HIGH", "LOW"],
            "kyc_status": ["FLAGGED", "VERIFIED"],
        }
    )


@pytest.fixture()
def anomaly_flags() -> dict[str, pd.DataFrame]:
    return {name: pd.DataFrame({"transaction_id": []}) for name in EMPTY_ANOMALY_FLAG_NAMES}


class TestBuildEnrichedHighRiskFrame:
    def test_only_high_risk_transactions_are_included(
        self, transactions, accounts, customers, anomaly_flags, risk_settings
    ) -> None:
        enriched = build_enriched_high_risk_frame(
            transactions, accounts, customers, anomaly_flags, risk_settings
        )
        assert list(enriched["transaction_id"]) == ["TX1"]

    def test_output_has_exactly_the_documented_columns(
        self, transactions, accounts, customers, anomaly_flags, risk_settings
    ) -> None:
        enriched = build_enriched_high_risk_frame(
            transactions, accounts, customers, anomaly_flags, risk_settings
        )
        assert set(enriched.columns) == {
            "transaction_id",
            "risk_score",
            "reasons",
            "masked_account_id",
            "account_status",
            "account_type",
            "customer_risk_category",
            "customer_kyc_status",
        }

    def test_masked_account_id_never_equals_the_raw_account_id(
        self, transactions, accounts, customers, anomaly_flags, risk_settings
    ) -> None:
        enriched = build_enriched_high_risk_frame(
            transactions, accounts, customers, anomaly_flags, risk_settings
        )
        row = enriched.iloc[0]
        assert row["masked_account_id"] != "ACC000008777"
        assert row["masked_account_id"] == "XXXXXXXX8777"

    def test_no_raw_account_id_or_customer_id_column_leaks_into_output(
        self, transactions, accounts, customers, anomaly_flags, risk_settings
    ) -> None:
        enriched = build_enriched_high_risk_frame(
            transactions, accounts, customers, anomaly_flags, risk_settings
        )
        assert "account_id" not in enriched.columns
        assert "customer_id" not in enriched.columns

    def test_enrichment_fields_are_correctly_joined(
        self, transactions, accounts, customers, anomaly_flags, risk_settings
    ) -> None:
        enriched = build_enriched_high_risk_frame(
            transactions, accounts, customers, anomaly_flags, risk_settings
        )
        row = enriched.iloc[0]
        assert row["account_status"] == "CLOSED"
        assert row["account_type"] == "SAVINGS"
        assert row["customer_risk_category"] == "HIGH"
        assert row["customer_kyc_status"] == "FLAGGED"

    def test_every_row_carries_non_empty_reasons(
        self, transactions, accounts, customers, anomaly_flags, risk_settings
    ) -> None:
        enriched = build_enriched_high_risk_frame(
            transactions, accounts, customers, anomaly_flags, risk_settings
        )
        assert all(len(reasons) > 0 for reasons in enriched["reasons"])

    def test_a_duplicated_transaction_id_does_not_fan_out_the_enriched_rows(
        self, accounts, customers, anomaly_flags, risk_settings
    ) -> None:
        # transaction_id is one of the dataset's own flagged dirty-data cases
        # (duplicate_transactions) - two distinct physical rows can share the
        # same id with different account/customer/amount. Merging the
        # high-risk lookup against `transactions` by transaction_id value
        # (instead of by row position) would match each such row against
        # both duplicates, inflating one high-risk transaction into two.
        duplicated_transactions = pd.DataFrame(
            {
                "transaction_id": ["TX1", "TX1"],
                "account_id": ["ACC000008777", "ACC000009999"],
                "customer_id": ["CUST1", "CUST2"],
                "transaction_amount": [500_000, 500_000],
                "source_location": ["Mumbai", "Delhi"],
                "destination_location": ["Mumbai", "Delhi"],
                "transaction_channel": ["ATM", "ATM"],
            }
        )
        enriched = build_enriched_high_risk_frame(
            duplicated_transactions, accounts, customers, anomaly_flags, risk_settings
        )
        assert len(enriched) == 2
        assert list(enriched["account_status"]) == ["CLOSED", "ACTIVE"]
        assert list(enriched["customer_risk_category"]) == ["HIGH", "LOW"]


class TestPaginate:
    def test_returns_the_requested_slice_and_total_count(self) -> None:
        frame = pd.DataFrame({"x": range(10)})
        page, total_count = paginate(frame, limit=3, offset=2)
        assert list(page["x"]) == [2, 3, 4]
        assert total_count == 10

    def test_offset_beyond_length_returns_empty_page_with_correct_total(self) -> None:
        frame = pd.DataFrame({"x": range(10)})
        page, total_count = paginate(frame, limit=5, offset=50)
        assert page.empty
        assert total_count == 10

    def test_limit_larger_than_remaining_rows_returns_only_what_is_left(self) -> None:
        frame = pd.DataFrame({"x": range(10)})
        page, total_count = paginate(frame, limit=100, offset=8)
        assert list(page["x"]) == [8, 9]
        assert total_count == 10
