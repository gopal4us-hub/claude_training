"""Unit tests for src.detection.risk_scoring / label_review using small
handcrafted fixtures covering normal and boundary/edge cases per the Lab 3
calibrated weights.
"""

from __future__ import annotations

import pandas as pd
import pytest

from src.common.config import RiskScoringSettings
from src.detection.label_review import find_fraud_flag_disagreements
from src.detection.risk_scoring import score_transactions, to_audit_frame

SETTINGS = RiskScoringSettings(
    risk_category_points={"LOW": 5, "MEDIUM": 15, "HIGH": 30},
    kyc_status_points={"VERIFIED": 0, "PENDING": 15, "REJECTED": 20, "EXPIRED": 20},
    anomaly_flag_weight=15,
    closed_account_activity_weight=25,
    large_amount_threshold=250_000,
    large_amount_weight=15,
    kyc_high_value_weight=50,
    cross_location_weight=0,
    digital_channel_weight=0,
    digital_channels=["MOBILE", "INTERNET_BANKING", "API"],
    high_risk_threshold=70,
)


def _transaction(txn_id: str, customer_id: str, amount: float = 1_000.0, **overrides) -> dict:
    row = {
        "transaction_id": txn_id,
        "customer_id": customer_id,
        "transaction_amount": amount,
        "source_location": "MUMBAI",
        "destination_location": "MUMBAI",
        "transaction_channel": "BRANCH",
    }
    row.update(overrides)
    return row


def _customer(customer_id: str, risk_category: str, kyc_status: str) -> dict:
    return {"customer_id": customer_id, "risk_category": risk_category, "kyc_status": kyc_status}


def _empty_flags() -> dict[str, pd.DataFrame]:
    empty = pd.DataFrame({"transaction_id": []})
    return {
        "invalid_customer_relationships": empty,
        "duplicate_transactions": empty,
        "negative_amount_transactions": empty,
        "future_dated_transactions": empty,
        "invalid_currency_transactions": empty,
        "closed_account_transactions": empty,
        "kyc_high_value_transactions": empty,
    }


class TestScoreTransactions:
    def test_low_risk_verified_customer_small_amount_is_not_high_risk(self) -> None:
        transactions = pd.DataFrame([_transaction("T1", "C1")])
        customers = pd.DataFrame([_customer("C1", "LOW", "VERIFIED")])
        scored = score_transactions(transactions, customers, _empty_flags(), SETTINGS)
        row = scored.iloc[0]
        assert row["risk_score"] == pytest.approx(5.0)
        assert row["is_high_risk"] == False
        assert row["reasons"] == ["LOW risk category (+5)"]

    def test_high_risk_category_bad_kyc_large_amount_closed_account_is_high_risk(self) -> None:
        transactions = pd.DataFrame(
            [_transaction("T1", "C1", amount=300_000.0)]
        )
        customers = pd.DataFrame([_customer("C1", "HIGH", "REJECTED")])
        flags = _empty_flags()
        flags["closed_account_transactions"] = pd.DataFrame({"transaction_id": ["T1"]})
        scored = score_transactions(transactions, customers, flags, SETTINGS)
        row = scored.iloc[0]
        # 30 (HIGH) + 20 (REJECTED) + 25 (closed-account) + 15 (large amount) = 90
        assert row["risk_score"] == pytest.approx(90.0)
        assert row["is_high_risk"] == True
        assert any("closed-account" in reason for reason in row["reasons"])
        assert any("HIGH risk category" in reason for reason in row["reasons"])

    def test_unknown_customer_overrides_score_to_100(self) -> None:
        transactions = pd.DataFrame([_transaction("T1", "C_UNKNOWN")])
        customers = pd.DataFrame([_customer("C1", "LOW", "VERIFIED")])
        flags = _empty_flags()
        flags["invalid_customer_relationships"] = pd.DataFrame({"transaction_id": ["T1"]})
        scored = score_transactions(transactions, customers, flags, SETTINGS)
        row = scored.iloc[0]
        assert row["risk_score"] == 100.0
        assert row["is_high_risk"] == True
        assert row["reasons"] == ["unknown customer relationship (BR-001) - overridden to 100"]

    def test_score_is_capped_at_100(self) -> None:
        transactions = pd.DataFrame([_transaction("T1", "C1", amount=300_000.0)])
        customers = pd.DataFrame([_customer("C1", "HIGH", "REJECTED")])
        flags = _empty_flags()
        flags["closed_account_transactions"] = pd.DataFrame({"transaction_id": ["T1"]})
        flags["kyc_high_value_transactions"] = pd.DataFrame({"transaction_id": ["T1"]})
        flags["duplicate_transactions"] = pd.DataFrame({"transaction_id": ["T1"]})
        flags["negative_amount_transactions"] = pd.DataFrame({"transaction_id": ["T1"]})
        scored = score_transactions(transactions, customers, flags, SETTINGS)
        # 30 + 20 + 25 + 15 + 50 + (2 * 15) = 170, capped at 100
        assert scored.iloc[0]["risk_score"] == 100.0

    @pytest.mark.parametrize(
        ("amount", "expect_bonus"),
        [(250_000.0, False), (250_000.01, True)],
    )
    def test_large_amount_boundary(self, amount: float, expect_bonus: bool) -> None:
        transactions = pd.DataFrame([_transaction("T1", "C1", amount=amount)])
        customers = pd.DataFrame([_customer("C1", "LOW", "VERIFIED")])
        scored = score_transactions(transactions, customers, _empty_flags(), SETTINGS)
        score = scored.iloc[0]["risk_score"]
        assert score == pytest.approx(5.0 + (15.0 if expect_bonus else 0.0))

    @pytest.mark.parametrize(
        ("anomaly_count", "expected_bonus_reason"),
        [(0, False), (2, True)],
    )
    def test_stacked_anomaly_flags_add_weighted_bonus(
        self, anomaly_count: int, expected_bonus_reason: bool
    ) -> None:
        transactions = pd.DataFrame([_transaction("T1", "C1")])
        customers = pd.DataFrame([_customer("C1", "LOW", "VERIFIED")])
        flags = _empty_flags()
        if anomaly_count:
            flags["duplicate_transactions"] = pd.DataFrame({"transaction_id": ["T1"]})
            flags["negative_amount_transactions"] = pd.DataFrame({"transaction_id": ["T1"]})
        scored = score_transactions(transactions, customers, flags, SETTINGS)
        row = scored.iloc[0]
        assert row["risk_score"] == pytest.approx(5.0 + 15.0 * anomaly_count)
        assert any("anomaly" in reason for reason in row["reasons"]) == expected_bonus_reason

    @pytest.mark.parametrize(
        ("risk_category_score", "expect_high_risk"),
        [(69.0, False), (70.0, True), (71.0, True)],
    )
    def test_high_risk_threshold_boundary(
        self, risk_category_score: float, expect_high_risk: bool
    ) -> None:
        boundary_settings = SETTINGS.model_copy(
            update={"risk_category_points": {"HIGH": risk_category_score}}
        )
        transactions = pd.DataFrame([_transaction("T1", "C1")])
        customers = pd.DataFrame([_customer("C1", "HIGH", "VERIFIED")])
        scored = score_transactions(transactions, customers, _empty_flags(), boundary_settings)
        row = scored.iloc[0]
        assert row["risk_score"] == pytest.approx(risk_category_score)
        assert row["is_high_risk"] == expect_high_risk

    def test_cross_location_bonus_applies_only_when_weight_is_nonzero_and_locations_differ(
        self,
    ) -> None:
        weighted_settings = SETTINGS.model_copy(update={"cross_location_weight": 10})
        transactions = pd.DataFrame(
            [_transaction("T1", "C1", source_location="MUMBAI", destination_location="DELHI")]
        )
        customers = pd.DataFrame([_customer("C1", "LOW", "VERIFIED")])
        scored = score_transactions(transactions, customers, _empty_flags(), weighted_settings)
        row = scored.iloc[0]
        assert row["risk_score"] == pytest.approx(5.0 + 10.0)
        assert any("cross-location" in reason for reason in row["reasons"])

    def test_digital_channel_bonus_applies_only_when_weight_is_nonzero_and_channel_matches(
        self,
    ) -> None:
        weighted_settings = SETTINGS.model_copy(update={"digital_channel_weight": 10})
        transactions = pd.DataFrame([_transaction("T1", "C1", transaction_channel="MOBILE")])
        customers = pd.DataFrame([_customer("C1", "LOW", "VERIFIED")])
        scored = score_transactions(transactions, customers, _empty_flags(), weighted_settings)
        row = scored.iloc[0]
        assert row["risk_score"] == pytest.approx(5.0 + 10.0)
        assert any("digital channel" in reason for reason in row["reasons"])

    def test_zero_weight_never_applies_bonus_even_when_conditions_match(self) -> None:
        transactions = pd.DataFrame(
            [
                _transaction(
                    "T1",
                    "C1",
                    source_location="MUMBAI",
                    destination_location="DELHI",
                    transaction_channel="MOBILE",
                )
            ]
        )
        customers = pd.DataFrame([_customer("C1", "LOW", "VERIFIED")])
        scored = score_transactions(transactions, customers, _empty_flags(), SETTINGS)
        row = scored.iloc[0]
        assert row["risk_score"] == pytest.approx(5.0)
        assert not any("cross-location" in reason for reason in row["reasons"])
        assert not any("digital channel" in reason for reason in row["reasons"])


class TestToAuditFrame:
    def test_only_high_risk_rows_are_projected(self) -> None:
        scored = pd.DataFrame(
            {
                "transaction_id": ["T1", "T2"],
                "risk_score": [90.0, 10.0],
                "is_high_risk": [True, False],
                "reasons": [["HIGH risk category (+30)"], ["no contributing risk factors identified"]],
            }
        )
        audit_frame = to_audit_frame(scored)
        assert list(audit_frame["transaction_id"]) == ["T1"]
        assert list(audit_frame.columns) == ["transaction_id", "rule_id", "reason"]

    def test_reason_embeds_score_and_joins_all_contributing_reasons(self) -> None:
        scored = pd.DataFrame(
            {
                "transaction_id": ["T1"],
                "risk_score": [90.0],
                "is_high_risk": [True],
                "reasons": [["HIGH risk category (+30)", "REJECTED KYC (+20)"]],
            }
        )
        audit_frame = to_audit_frame(scored)
        row = audit_frame.iloc[0]
        assert row["rule_id"] == "RISK-SCORE"
        assert row["reason"] == "score=90: HIGH risk category (+30); REJECTED KYC (+20)"

    def test_no_high_risk_rows_produces_empty_frame(self) -> None:
        scored = pd.DataFrame(
            {
                "transaction_id": ["T1"],
                "risk_score": [10.0],
                "is_high_risk": [False],
                "reasons": [["no contributing risk factors identified"]],
            }
        )
        assert to_audit_frame(scored).empty


class TestFindFraudFlagDisagreements:
    def test_agreement_produces_no_rows(self) -> None:
        scored = pd.DataFrame(
            {"transaction_id": ["T1", "T2"], "is_high_risk": [True, False]}
        )
        transactions = pd.DataFrame(
            {"transaction_id": ["T1", "T2"], "fraud_flag": ["Y", "N"]}
        )
        disagreements = find_fraud_flag_disagreements(scored, transactions)
        assert disagreements.empty

    def test_disagreement_is_surfaced_with_both_values(self) -> None:
        scored = pd.DataFrame({"transaction_id": ["T1"], "is_high_risk": [True]})
        transactions = pd.DataFrame({"transaction_id": ["T1"], "fraud_flag": ["N"]})
        disagreements = find_fraud_flag_disagreements(scored, transactions)
        assert len(disagreements) == 1
        row = disagreements.iloc[0]
        assert row["transaction_id"] == "T1"
        assert row["is_high_risk"] == True
        assert row["fraud_flag"] == "N"
        assert row["rule_id"] == "FRAUD-FLAG-DISAGREEMENT"
