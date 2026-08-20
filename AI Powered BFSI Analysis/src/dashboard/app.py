"""AI-Powered BFSI Analysis - explainable dashboard (CLAUDE.md S2: "the
explainable dashboard is the primary deliverable").

Read-only visualization layer over the already-tested Lab 2-6 pipeline: it
recomputes rule/score output live for display via st.cache_data, and does
not itself write to the audit log (see src/dashboard/views/audit_log.py for
why). No raw account_id, customer_name, city, occupation, income, or balance
field is loaded or shown anywhere - same data-minimization/masking decisions
made for the Lab 6 API, and for the same reason: there is no authentication
system in this project, so there is no enforceable basis for a role-based
unmask control.

Run with: streamlit run src/dashboard/app.py
"""

from __future__ import annotations

import streamlit as st

from src.common.config import DEFAULT_SETTINGS_PATH, load_settings
from src.dashboard.views import (
    audit_log,
    data_quality,
    incidents,
    overview,
    risk_transactions,
    test_quality,
)

st.set_page_config(page_title="AI-Powered BFSI Analysis", layout="wide")

st.title("AI-Powered BFSI Analysis")
st.caption(
    "AI detects and recommends -> a human reviews and makes the final "
    "banking decision. Every flag below carries a reason; nothing here takes "
    "an automated action on any account, customer, or transaction."
)

if st.sidebar.button("Refresh data"):
    st.cache_data.clear()

settings = load_settings(DEFAULT_SETTINGS_PATH)
st.sidebar.success("Settings loaded from config/settings.yaml")

tabs = st.tabs(
    [
        "Overview",
        "High-Risk Transactions",
        "Data Quality",
        "Incidents & API",
        "Test Quality",
        "Audit Log",
    ]
)

with tabs[0]:
    overview.render(settings)
with tabs[1]:
    risk_transactions.render(settings)
with tabs[2]:
    data_quality.render(settings)
with tabs[3]:
    incidents.render(settings)
with tabs[4]:
    test_quality.render(settings)
with tabs[5]:
    audit_log.render(settings)
