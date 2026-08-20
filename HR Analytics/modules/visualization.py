"""Plotly figure builders for the HR analytics dashboard.

All figures share a light corporate palette and gracefully return an empty
placeholder figure when required data isn't available.
"""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from modules.analytics import (
    first_present_column,
    ATTRITION_COL_CANDIDATES,
    DEPARTMENT_COL_CANDIDATES,
    TENURE_COL_CANDIDATES,
    SATISFACTION_COL_CANDIDATES,
    attrition_flag,
    attrition_by_dimension,
)

PRIMARY = "#1F4E79"
ACCENT = "#2E86AB"
MUTED = "#A9B7C6"
BACKGROUND = "#FFFFFF"
FONT_COLOR = "#1B1F23"

LAYOUT_DEFAULTS = dict(
    paper_bgcolor=BACKGROUND,
    plot_bgcolor=BACKGROUND,
    font=dict(color=FONT_COLOR, family="Segoe UI, Helvetica, Arial, sans-serif"),
    margin=dict(l=40, r=20, t=50, b=40),
)


def _empty_figure(message: str) -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text=message, showarrow=False, font=dict(size=14, color=MUTED))
    fig.update_layout(**LAYOUT_DEFAULTS, xaxis=dict(visible=False), yaxis=dict(visible=False))
    return fig


def attrition_by_department_chart(df: pd.DataFrame) -> go.Figure:
    dept_col = first_present_column(df, DEPARTMENT_COL_CANDIDATES)
    if dept_col is None:
        return _empty_figure("No department column found in this dataset.")
    grouped = attrition_by_dimension(df, dept_col)
    if grouped.empty:
        return _empty_figure("No attrition column found in this dataset.")
    fig = px.bar(
        grouped, x=dept_col, y="attrition_rate_pct", text="attrition_rate_pct",
        color_discrete_sequence=[PRIMARY], title="Attrition Rate by Department",
    )
    fig.update_traces(texttemplate="%{text}%", textposition="outside")
    fig.update_layout(**LAYOUT_DEFAULTS, yaxis_title="Attrition Rate (%)", xaxis_title=dept_col)
    return fig


def tenure_distribution_chart(df: pd.DataFrame) -> go.Figure:
    tenure_col = first_present_column(df, TENURE_COL_CANDIDATES)
    if tenure_col is None:
        return _empty_figure("No tenure column found in this dataset.")
    fig = px.histogram(
        df, x=tenure_col, nbins=20, color_discrete_sequence=[ACCENT],
        title="Employee Tenure Distribution",
    )
    fig.update_layout(**LAYOUT_DEFAULTS, yaxis_title="Employee Count", xaxis_title=tenure_col)
    return fig


def satisfaction_vs_attrition_chart(df: pd.DataFrame) -> go.Figure:
    satisfaction_col = first_present_column(df, SATISFACTION_COL_CANDIDATES)
    attrition_col = first_present_column(df, ATTRITION_COL_CANDIDATES)
    if satisfaction_col is None or attrition_col is None:
        return _empty_figure("Satisfaction or attrition column not found in this dataset.")
    plot_df = df.copy()
    plot_df["Attrition"] = attrition_flag(df, attrition_col).map({True: "Yes", False: "No"})
    fig = px.box(
        plot_df, x="Attrition", y=satisfaction_col, color="Attrition",
        color_discrete_map={"Yes": PRIMARY, "No": MUTED},
        title="Job Satisfaction vs. Attrition",
    )
    fig.update_layout(**LAYOUT_DEFAULTS, showlegend=False)
    return fig


def income_by_department_chart(df: pd.DataFrame) -> go.Figure:
    from modules.analytics import INCOME_COL_CANDIDATES
    income_col = first_present_column(df, INCOME_COL_CANDIDATES)
    dept_col = first_present_column(df, DEPARTMENT_COL_CANDIDATES)
    if income_col is None or dept_col is None:
        return _empty_figure("Income or department column not found in this dataset.")
    fig = px.box(
        df, x=dept_col, y=income_col, color_discrete_sequence=[PRIMARY],
        title="Income Distribution by Department",
    )
    fig.update_layout(**LAYOUT_DEFAULTS)
    return fig
