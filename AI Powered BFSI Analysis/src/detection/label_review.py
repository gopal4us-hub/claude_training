"""BR-011 (second half): compare the derived risk classification against the
dataset's existing ``fraud_flag`` label and surface disagreements.

This is a human-review artifact, not an auto-correction - CLAUDE.md S1/S5.3:
AI only detects and recommends, a human makes the final call on which label
(if either) was wrong.
"""

from __future__ import annotations

import pandas as pd


def find_fraud_flag_disagreements(
    scored: pd.DataFrame, transactions: pd.DataFrame
) -> pd.DataFrame:
    """Return rows where ``is_high_risk`` disagrees with ``fraud_flag``.

    ``scored`` must have transaction_id/is_high_risk (from
    ``src.detection.risk_scoring.score_transactions``); ``transactions`` must
    have transaction_id/fraud_flag. Returns transaction_id, is_high_risk,
    fraud_flag, rule_id, reason - shaped for both human review and
    ``src.governance.audit.append_audit_records``.
    """
    merged = scored.merge(
        transactions[["transaction_id", "fraud_flag"]], on="transaction_id", how="left"
    )
    disagreement_mask = merged["is_high_risk"] != (merged["fraud_flag"] == "Y")
    disagreements = merged.loc[
        disagreement_mask, ["transaction_id", "is_high_risk", "fraud_flag"]
    ].copy()
    disagreements["rule_id"] = "FRAUD-FLAG-DISAGREEMENT"
    disagreements["reason"] = disagreements.apply(
        lambda row: (
            f"derived is_high_risk={row['is_high_risk']} disagrees with "
            f"recorded fraud_flag={row['fraud_flag']!r} - needs human review"
        ),
        axis=1,
    )
    return disagreements.reset_index(drop=True)
