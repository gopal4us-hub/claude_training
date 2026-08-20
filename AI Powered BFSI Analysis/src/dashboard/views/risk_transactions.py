"""High-risk transactions tab - reuses the exact Lab 6 enrichment logic so
the dashboard and the API never disagree on what "high-risk" or "masked"
mean."""

from __future__ import annotations

import streamlit as st

from src.api.service import build_enriched_high_risk_frame
from src.common.config import Settings
from src.dashboard.data import load_core_datasets, load_lab02_data_quality_flags


def render(settings: Settings) -> None:
    st.caption(
        "Fields shown are risk-relevant only (account_status, account_type, "
        "customer risk_category/kyc_status) - no customer_name, city, "
        "occupation, income, or balance fields are loaded or displayed. "
        "account_id is always masked; there is no unmask control because this "
        "project has no authentication system to enforce one (same decision "
        "as the Lab 6 API)."
    )

    customers, accounts, transactions = load_core_datasets(settings)
    anomaly_flags = load_lab02_data_quality_flags(settings)
    enriched = build_enriched_high_risk_frame(
        transactions, accounts, customers, anomaly_flags, settings.risk_scoring
    )

    columns = st.columns(3)
    with columns[0]:
        min_risk_score = st.slider("Minimum risk score", 0, 100, 0)
    with columns[1]:
        status_options = sorted(enriched["account_status"].dropna().unique())
        status_filter = st.multiselect("Account status", status_options)
    with columns[2]:
        risk_category_options = sorted(enriched["customer_risk_category"].dropna().unique())
        risk_category_filter = st.multiselect("Customer risk category", risk_category_options)

    filtered = enriched.loc[enriched["risk_score"] >= min_risk_score]
    if status_filter:
        filtered = filtered.loc[filtered["account_status"].isin(status_filter)]
    if risk_category_filter:
        filtered = filtered.loc[filtered["customer_risk_category"].isin(risk_category_filter)]

    st.write(f"{len(filtered)} of {len(enriched)} high-risk transactions match the current filters.")

    display = filtered.copy()
    display["reasons"] = display["reasons"].apply(lambda reasons: "; ".join(reasons))
    st.dataframe(
        display.sort_values("risk_score", ascending=False),
        width="stretch",
        hide_index=True,
    )
