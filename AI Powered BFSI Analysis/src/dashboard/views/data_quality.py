"""Lab 2 data-quality rule flags - one expander per rule, each citing its
rule name (CLAUDE.md S5.2: rule-based flags cite the rule they came from)."""

from __future__ import annotations

import streamlit as st

from src.common.config import Settings
from src.dashboard.data import load_lab02_data_quality_flags

RULE_DESCRIPTIONS: dict[str, str] = {
    "duplicate_transactions": "Transaction IDs appearing more than once.",
    "invalid_customer_relationships": "BR-001: transaction references a customer_id/account_id pair that doesn't exist or doesn't match.",
    "negative_amount_transactions": "transaction_amount is negative.",
    "future_dated_transactions": "transaction_datetime is after the configured reporting period end.",
    "closed_account_transactions": "BR-004: SUCCESS transaction posted against a CLOSED account.",
    "invalid_currency_transactions": "currency is not in the configured list of valid settlement currencies.",
    "kyc_high_value_transactions": "BR-005: high-value transaction on an account with REJECTED/EXPIRED KYC.",
}


def render(settings: Settings) -> None:
    flags = load_lab02_data_quality_flags(settings)
    for rule_name, flagged in flags.items():
        with st.expander(f"{rule_name} — {len(flagged)} flagged", expanded=False):
            st.caption(RULE_DESCRIPTIONS.get(rule_name, ""))
            st.dataframe(flagged, width="stretch", hide_index=True)
