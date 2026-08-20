"""Pandas-based HR analytics: KPIs and attrition drivers.

Every function degrades gracefully when expected columns are absent -- it
returns partial results rather than raising, since uploaded datasets may not
follow a fixed schema.
"""
from typing import Any

import pandas as pd

ATTRITION_COL_CANDIDATES = ("Attrition", "attrition", "Left", "left", "Churn")
INCOME_COL_CANDIDATES = ("MonthlyIncome", "Salary", "AnnualIncome", "Income")
TENURE_COL_CANDIDATES = ("YearsAtCompany", "Tenure", "YearsOfService")
SATISFACTION_COL_CANDIDATES = ("JobSatisfaction", "Satisfaction", "EmployeeSatisfaction")
DEPARTMENT_COL_CANDIDATES = ("Department", "department", "Dept")


def first_present_column(df: pd.DataFrame, candidates: tuple[str, ...]) -> str | None:
    for name in candidates:
        if name in df.columns:
            return name
    return None


def attrition_flag(df: pd.DataFrame, attrition_col: str) -> pd.Series:
    series = df[attrition_col]
    if series.dtype == bool:
        return series
    return series.astype(str).str.strip().str.lower().isin(["yes", "1", "true", "left"])


def compute_kpis(df: pd.DataFrame) -> dict[str, Any]:
    """Compute headline KPI cards. Missing source columns are simply omitted."""
    kpis: dict[str, Any] = {"headcount": int(len(df))}

    attrition_col = first_present_column(df, ATTRITION_COL_CANDIDATES)
    if attrition_col:
        flag = attrition_flag(df, attrition_col)
        kpis["attrition_count"] = int(flag.sum())
        kpis["attrition_rate_pct"] = round(float(flag.mean() * 100), 2)

    income_col = first_present_column(df, INCOME_COL_CANDIDATES)
    if income_col:
        kpis["avg_monthly_income"] = round(float(df[income_col].dropna().mean()), 2)

    tenure_col = first_present_column(df, TENURE_COL_CANDIDATES)
    if tenure_col:
        kpis["avg_tenure_years"] = round(float(df[tenure_col].dropna().mean()), 2)

    satisfaction_col = first_present_column(df, SATISFACTION_COL_CANDIDATES)
    if satisfaction_col:
        kpis["avg_job_satisfaction"] = round(float(df[satisfaction_col].dropna().mean()), 2)

    dept_col = first_present_column(df, DEPARTMENT_COL_CANDIDATES)
    if dept_col:
        kpis["department_count"] = int(df[dept_col].nunique())

    return kpis


def attrition_by_dimension(df: pd.DataFrame, column: str) -> pd.DataFrame:
    """Attrition rate grouped by an arbitrary categorical column."""
    attrition_col = first_present_column(df, ATTRITION_COL_CANDIDATES)
    if attrition_col is None or column not in df.columns:
        return pd.DataFrame(columns=[column, "attrition_rate_pct", "headcount"])

    flag = attrition_flag(df, attrition_col)
    grouped = (
        pd.DataFrame({column: df[column], "attrition": flag})
        .groupby(column, dropna=False)
        .agg(attrition_rate_pct=("attrition", lambda s: round(float(s.mean() * 100), 2)), headcount=("attrition", "size"))
        .reset_index()
        .sort_values("attrition_rate_pct", ascending=False)
    )
    return grouped


def attrition_drivers(df: pd.DataFrame, top_n: int = 5) -> dict[str, Any]:
    """Identify which numeric/categorical fields correlate most with attrition."""
    attrition_col = first_present_column(df, ATTRITION_COL_CANDIDATES)
    if attrition_col is None:
        return {"numeric": [], "categorical": []}

    flag = attrition_flag(df, attrition_col).astype(int)

    numeric_cols = [
        c for c in df.select_dtypes(include="number").columns
        if c != attrition_col
    ]
    numeric_drivers = []
    for col in numeric_cols:
        series = df[col]
        if series.dropna().nunique() < 2:
            continue
        corr = series.corr(flag)
        if pd.notna(corr):
            numeric_drivers.append({"feature": col, "correlation_with_attrition": round(float(corr), 3)})
    numeric_drivers.sort(key=lambda d: abs(d["correlation_with_attrition"]), reverse=True)

    categorical_cols = [
        c for c in df.select_dtypes(include=["object", "category", "str"]).columns
        if c != attrition_col
    ]
    categorical_drivers = []
    for col in categorical_cols:
        grouped = attrition_by_dimension(df, col)
        if grouped.empty:
            continue
        spread = float(grouped["attrition_rate_pct"].max() - grouped["attrition_rate_pct"].min())
        top_row = grouped.iloc[0]
        categorical_drivers.append({
            "feature": col,
            "highest_attrition_group": str(top_row[col]),
            "highest_attrition_rate_pct": float(top_row["attrition_rate_pct"]),
            "spread_pct_points": round(spread, 2),
        })
    categorical_drivers.sort(key=lambda d: d["spread_pct_points"], reverse=True)

    return {
        "numeric": numeric_drivers[:top_n],
        "categorical": categorical_drivers[:top_n],
    }


def apply_filters(df: pd.DataFrame, filters: dict[str, Any]) -> pd.DataFrame:
    """Apply a dict of {column: selected_values-or-range} filters to a dataframe."""
    filtered = df
    for column, selection in filters.items():
        if column not in filtered.columns or selection is None:
            continue
        if isinstance(selection, tuple) and len(selection) == 2:
            low, high = selection
            filtered = filtered[filtered[column].between(low, high)]
        elif isinstance(selection, list) and selection:
            filtered = filtered[filtered[column].isin(selection)]
    return filtered
