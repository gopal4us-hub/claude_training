"""Builds the enriched high-risk-transaction view served by the Lab 6 API.

Reuses Lab 2/3's already-tested detection pipeline
(``src.validation.run_data_quality.run_all_checks`` +
``src.detection.risk_scoring.score_transactions``) rather than re-deriving
risk from scratch - this module is a read-only serving layer over that
existing, audited model, not a new detection decision.

Only risk-relevant fields are exposed (CLAUDE.md S6 data minimization) -
no customer_name/city/occupation/income/balance - and the account
identifier is always masked (CLAUDE.md S3/S8), never returned raw.
"""

from __future__ import annotations

import pandas as pd

from src.common.config import RiskScoringSettings
from src.detection.risk_scoring import score_transactions
from src.privacy.masking import mask_identifier

ENRICHED_COLUMNS = [
    "transaction_id",
    "risk_score",
    "reasons",
    "masked_account_id",
    "account_status",
    "account_type",
    "customer_risk_category",
    "customer_kyc_status",
]


def build_enriched_high_risk_frame(
    transactions: pd.DataFrame,
    accounts: pd.DataFrame,
    customers: pd.DataFrame,
    anomaly_flags: dict[str, pd.DataFrame],
    risk_scoring_settings: RiskScoringSettings,
) -> pd.DataFrame:
    """Score every transaction, keep only the high-risk ones, and enrich them
    with masked account/customer context.

    Returns a DataFrame with exactly ``ENRICHED_COLUMNS`` - no raw account_id,
    customer_id, or other unlisted field is retained in the output.
    """
    scored = score_transactions(transactions, customers, anomaly_flags, risk_scoring_settings)
    high_risk = scored.loc[scored["is_high_risk"], ["transaction_id", "risk_score", "reasons"]]

    # transaction_id is not guaranteed unique (duplicate_transactions is one of
    # the dataset's own flagged dirty-data cases), so looking up account_id/
    # customer_id by merging on transaction_id would fan out one high-risk row
    # into N rows for every other row sharing that id elsewhere in the table.
    # score_transactions preserves transactions' original row order/index, so
    # join on the (positionally aligned) index instead - one high-risk row in,
    # exactly one enriched row out, each keeping its own true account/customer.
    enriched = high_risk.join(transactions[["account_id", "customer_id"]])
    enriched = enriched.merge(
        accounts[["account_id", "account_status", "account_type"]], on="account_id", how="left"
    )
    enriched = enriched.merge(
        customers[["customer_id", "risk_category", "kyc_status"]], on="customer_id", how="left"
    )
    enriched["masked_account_id"] = enriched["account_id"].map(mask_identifier)
    enriched = enriched.rename(
        columns={"risk_category": "customer_risk_category", "kyc_status": "customer_kyc_status"}
    )
    return enriched[ENRICHED_COLUMNS].reset_index(drop=True)


def paginate(frame: pd.DataFrame, limit: int, offset: int) -> tuple[pd.DataFrame, int]:
    """Return the ``[offset:offset+limit]`` page plus the frame's total row
    count. An offset beyond the frame's length yields an empty page, not an
    error - the caller already validated ``limit``/``offset`` are non-negative.
    """
    total_count = len(frame)
    page = frame.iloc[offset : offset + limit].reset_index(drop=True)
    return page, total_count
