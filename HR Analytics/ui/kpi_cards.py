"""Renders the KPI card row at the top of the dashboard."""
from typing import Any

KPI_LABELS = {
    "headcount": "Headcount",
    "attrition_count": "Attrition Count",
    "attrition_rate_pct": "Attrition Rate",
    "avg_monthly_income": "Avg. Monthly Income",
    "avg_tenure_years": "Avg. Tenure (yrs)",
    "avg_job_satisfaction": "Avg. Job Satisfaction",
    "department_count": "Departments",
}


def _format_value(key: str, value: Any) -> str:
    if key == "attrition_rate_pct":
        return f"{value}%"
    if key == "avg_monthly_income":
        return f"${value:,.0f}"
    if isinstance(value, float):
        return f"{value:,.2f}"
    if isinstance(value, int):
        return f"{value:,}"
    return str(value)


def render_kpi_cards(st_module, kpis: dict[str, Any]) -> None:
    if not kpis:
        st_module.info("No KPIs could be computed from this dataset.")
        return

    ordered_keys = [k for k in KPI_LABELS if k in kpis]
    columns = st_module.columns(len(ordered_keys)) if ordered_keys else []
    for col, key in zip(columns, ordered_keys):
        with col:
            st_module.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-label">{KPI_LABELS[key]}</div>
                    <div class="kpi-value">{_format_value(key, kpis[key])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
