"""HR Analytics AI Application -- Streamlit entrypoint.

User -> Frontend -> Data Validation -> Analytics Engine -> AI/LLM Layer -> Dashboard + Chatbot
"""
import pandas as pd
import streamlit as st

from config import SAMPLE_CSV_PATH, has_llm_access
from modules import governance
from modules.analytics import apply_filters, compute_kpis
from modules.ai_workflow import generate_recommendations
from modules.data_validation import validate_uploaded_file
from modules.visualization import (
    attrition_by_department_chart,
    income_by_department_chart,
    satisfaction_vs_attrition_chart,
    tenure_distribution_chart,
)
from ui import styles
from ui.chatbot import render_chatbot
from ui.filters import render_filters
from ui.kpi_cards import render_kpi_cards

st.set_page_config(page_title="HR Analytics", page_icon="📊", layout="wide")
styles.inject(st)


@st.cache_data(show_spinner=False)
def _load_sample_dataframe() -> pd.DataFrame:
    return pd.read_csv(SAMPLE_CSV_PATH)


def _load_dataset() -> tuple[pd.DataFrame, list[str]]:
    st.sidebar.subheader("Dataset")
    uploaded_file = st.sidebar.file_uploader("Upload HR data (CSV or Excel)", type=["csv", "xlsx", "xls"])

    warnings: list[str] = []
    if uploaded_file is None:
        st.sidebar.caption("No file uploaded -- showing the bundled sample dataset.")
        return _load_sample_dataframe(), warnings

    result = validate_uploaded_file(uploaded_file.name, uploaded_file.getvalue())
    governance.audit_log(
        "file_upload",
        st.session_state.get("role", "Viewer"),
        f"file={uploaded_file.name} valid={result.is_valid}",
    )

    if not result.is_valid:
        for error in result.errors:
            st.sidebar.error(error)
        st.warning("The uploaded file could not be used. Showing the bundled sample dataset instead.")
        return _load_sample_dataframe(), warnings

    for warning in result.warnings:
        st.sidebar.warning(warning)
    return result.dataframe, result.warnings


def main() -> None:
    st.title("📊 HR Analytics Dashboard")
    st.caption("Attrition patterns, KPIs, and an AI assistant grounded in your uploaded data.")

    st.sidebar.subheader("Access role")
    role = st.sidebar.selectbox("Role", options=("Viewer", "HR Manager", "Admin"), index=0)
    st.session_state["role"] = governance.validate_role(role)

    df = _load_dataset()[0]

    filters = render_filters(st, df)
    filtered_df = apply_filters(df, filters)

    if filtered_df.empty:
        st.warning("No rows match the current filters. Adjust filters in the sidebar.")
        return

    kpis = compute_kpis(filtered_df)
    render_kpi_cards(st, kpis)

    st.divider()
    chart_col_1, chart_col_2 = st.columns(2)
    with chart_col_1:
        st.plotly_chart(attrition_by_department_chart(filtered_df), width="stretch")
        st.plotly_chart(tenure_distribution_chart(filtered_df), width="stretch")
    with chart_col_2:
        st.plotly_chart(satisfaction_vs_attrition_chart(filtered_df), width="stretch")
        st.plotly_chart(income_by_department_chart(filtered_df), width="stretch")

    st.divider()
    with st.expander("🤖 AI-generated recommendations", expanded=False):
        if not has_llm_access():
            st.info("Configure ANTHROPIC_API_KEY in .env to enable AI-generated recommendations.")
        elif st.button("Generate recommendations"):
            with st.spinner("Analyzing attrition drivers..."):
                st.markdown(generate_recommendations(filtered_df, role=st.session_state["role"]))

    if governance.can_view_raw_table(st.session_state["role"]):
        with st.expander("Raw data (masked per role)", expanded=False):
            st.dataframe(governance.mask_identifiers(filtered_df, st.session_state["role"]), width="stretch")

    st.divider()
    render_chatbot(st, filtered_df, role=st.session_state["role"])


if __name__ == "__main__":
    main()
