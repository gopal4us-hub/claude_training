"""Explainable additive risk-scoring model (Lab 3).

Deliberately does NOT read the transactions.csv ``risk_score`` column - that is
the label this module approximates from first-principles features, not an
input to it. Reads only what the model needs: transaction amount/channel/
location, customer risk_category/kyc_status, and the Lab 2 data-quality /
BR-004 / BR-005 flags (``src.validation.run_data_quality.run_all_checks``).

Every scored transaction carries a ``reasons`` list attributing each point
contribution to the config-driven weight that produced it - CLAUDE.md S5.1:
no flag without an explainable reason. Weights live in
config/settings.yaml under ``risk_scoring`` (CLAUDE.md S4: thresholds are a
business decision, not hardcoded logic) and were calibrated against
expected_high_risk_transactions.csv; see the Lab 3 plan for the calibration
method and its documented limitations (2 residual false negatives, 1 residual
false positive - not chased to an exact match to avoid overfitting the
synthetic generator's noise).
"""

from __future__ import annotations

import pandas as pd

from src.common.config import RiskScoringSettings

UNKNOWN_CUSTOMER_OVERRIDE_SCORE = 100.0

# Lab-2 anomaly flags that contribute to the generic "data anomaly" bonus.
# invalid_customer_relationships is excluded here - it short-circuits to the
# override above instead. closed_account_transactions and
# kyc_high_value_transactions are excluded - they have their own dedicated,
# higher weights below.
ANOMALY_FLAG_NAMES = (
    "duplicate_transactions",
    "negative_amount_transactions",
    "future_dated_transactions",
    "invalid_currency_transactions",
)


def score_transactions(
    transactions: pd.DataFrame,
    customers: pd.DataFrame,
    anomaly_flags: dict[str, pd.DataFrame],
    settings: RiskScoringSettings,
) -> pd.DataFrame:
    """Score every transaction 0-100 and classify high-risk, with reasons.

    ``anomaly_flags`` is the dict returned by
    ``src.validation.run_data_quality.run_all_checks`` - reused directly
    rather than recomputed, so Lab 2 and Lab 3 always agree on rule
    definitions.

    Returns a DataFrame with one row per transaction: transaction_id,
    risk_score (float, 0-100), is_high_risk (bool), reasons (list[str]).
    """
    merged = transactions.merge(
        customers[["customer_id", "kyc_status", "risk_category"]],
        on="customer_id",
        how="left",
    )

    unknown_customer_ids = set(anomaly_flags["invalid_customer_relationships"]["transaction_id"])
    anomaly_ids_by_flag = {
        flag_name: set(anomaly_flags[flag_name]["transaction_id"])
        for flag_name in ANOMALY_FLAG_NAMES
    }
    closed_account_ids = set(anomaly_flags["closed_account_transactions"]["transaction_id"])
    kyc_high_value_ids = set(anomaly_flags["kyc_high_value_transactions"]["transaction_id"])

    scores: list[float] = []
    high_risk_flags: list[bool] = []
    reasons_per_row: list[list[str]] = []

    for row in merged.itertuples(index=False):
        txn_id = row.transaction_id
        if txn_id in unknown_customer_ids:
            scores.append(UNKNOWN_CUSTOMER_OVERRIDE_SCORE)
            high_risk_flags.append(True)
            reasons_per_row.append(["unknown customer relationship (BR-001) - overridden to 100"])
            continue

        reasons: list[str] = []
        points = 0.0

        risk_category_points = settings.risk_category_points.get(row.risk_category, 0.0)
        if risk_category_points:
            points += risk_category_points
            reasons.append(f"{row.risk_category} risk category (+{risk_category_points:g})")

        kyc_points = settings.kyc_status_points.get(row.kyc_status, 0.0)
        if kyc_points:
            points += kyc_points
            reasons.append(f"KYC not verified: {row.kyc_status} (+{kyc_points:g})")

        anomaly_count = sum(txn_id in ids for ids in anomaly_ids_by_flag.values())
        if anomaly_count:
            bonus = settings.anomaly_flag_weight * anomaly_count
            points += bonus
            reasons.append(f"{anomaly_count} data-quality anomaly(ies) present (+{bonus:g})")

        if txn_id in closed_account_ids:
            points += settings.closed_account_activity_weight
            reasons.append(
                "closed-account SUCCESS activity "
                f"(BR-004, +{settings.closed_account_activity_weight:g})"
            )

        if row.transaction_amount > settings.large_amount_threshold:
            points += settings.large_amount_weight
            reasons.append(
                f"transaction_amount above {settings.large_amount_threshold:g} "
                f"(+{settings.large_amount_weight:g})"
            )

        if txn_id in kyc_high_value_ids:
            points += settings.kyc_high_value_weight
            reasons.append(
                "high-value transaction with REJECTED/EXPIRED KYC "
                f"(BR-005, +{settings.kyc_high_value_weight:g})"
            )

        if settings.cross_location_weight and row.source_location != row.destination_location:
            points += settings.cross_location_weight
            reasons.append(f"cross-location transaction (+{settings.cross_location_weight:g})")

        if settings.digital_channel_weight and row.transaction_channel in settings.digital_channels:
            points += settings.digital_channel_weight
            reasons.append(
                f"digital channel: {row.transaction_channel} "
                f"(+{settings.digital_channel_weight:g})"
            )

        capped_score = min(100.0, points)
        scores.append(capped_score)
        high_risk_flags.append(capped_score >= settings.high_risk_threshold)
        reasons_per_row.append(reasons if reasons else ["no contributing risk factors identified"])

    return pd.DataFrame(
        {
            "transaction_id": merged["transaction_id"],
            "risk_score": scores,
            "is_high_risk": high_risk_flags,
            "reasons": reasons_per_row,
        }
    )


def to_audit_frame(scored: pd.DataFrame) -> pd.DataFrame:
    """Project only the high-risk rows into the shape governance.audit expects
    (transaction_id, rule_id, reason) - advisory flags only, never an
    automated action (CLAUDE.md S5.3).
    """
    high_risk = scored.loc[scored["is_high_risk"]].copy()
    high_risk["rule_id"] = "RISK-SCORE"
    if high_risk.empty:
        # DataFrame.apply(axis=1) never calls the row function on an empty frame,
        # so it can't infer a Series result and falls back to returning the frame
        # unchanged - assigning that back to "reason" then fails. Build the
        # column directly instead of going through apply() for this case.
        high_risk["reason"] = pd.Series(dtype=str)
    else:
        high_risk["reason"] = high_risk.apply(
            lambda row: f"score={row['risk_score']:g}: " + "; ".join(row["reasons"]), axis=1
        )
    return high_risk[["transaction_id", "rule_id", "reason"]]
