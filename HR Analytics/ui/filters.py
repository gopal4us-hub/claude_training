"""Sidebar filters built dynamically from whatever columns the dataset has."""
from typing import Any

import pandas as pd

MAX_CATEGORICAL_OPTIONS = 30
CANDIDATE_CATEGORICAL_COLUMNS = ("Department", "Gender", "JobRole", "MaritalStatus", "OverTime", "EducationField")
CANDIDATE_NUMERIC_RANGE_COLUMNS = ("Age", "YearsAtCompany", "MonthlyIncome", "DistanceFromHome")


def render_filters(st_module, df: pd.DataFrame) -> dict[str, Any]:
    st_module.sidebar.subheader("Filters")

    if st_module.sidebar.button("Reset filters"):
        for key in list(st_module.session_state.keys()):
            if key.startswith("filter_"):
                del st_module.session_state[key]

    filters: dict[str, Any] = {}

    for column in CANDIDATE_CATEGORICAL_COLUMNS:
        if column not in df.columns:
            continue
        options = sorted(df[column].dropna().unique().tolist())
        if not options or len(options) > MAX_CATEGORICAL_OPTIONS:
            continue
        key = f"filter_{column}"
        selected = st_module.sidebar.multiselect(column, options=options, default=options, key=key)
        filters[column] = selected

    for column in CANDIDATE_NUMERIC_RANGE_COLUMNS:
        if column not in df.columns:
            continue
        series = df[column].dropna()
        if series.empty:
            continue
        min_val, max_val = float(series.min()), float(series.max())
        if min_val == max_val:
            continue
        key = f"filter_{column}"
        selected_range = st_module.sidebar.slider(
            column, min_value=min_val, max_value=max_val, value=(min_val, max_val), key=key
        )
        filters[column] = selected_range

    return filters
