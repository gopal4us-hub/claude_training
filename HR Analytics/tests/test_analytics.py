from modules.analytics import apply_filters, attrition_by_dimension, attrition_drivers, compute_kpis


def test_compute_kpis_headcount_and_attrition_rate(sample_df):
    kpis = compute_kpis(sample_df)
    assert kpis["headcount"] == 6
    assert kpis["attrition_count"] == 3
    assert kpis["attrition_rate_pct"] == 50.0


def test_compute_kpis_averages(sample_df):
    kpis = compute_kpis(sample_df)
    assert kpis["avg_tenure_years"] == round(sample_df["YearsAtCompany"].mean(), 2)
    assert kpis["department_count"] == 3


def test_compute_kpis_degrades_gracefully_without_expected_columns():
    import pandas as pd

    minimal_df = pd.DataFrame({"Foo": [1, 2, 3]})
    kpis = compute_kpis(minimal_df)
    assert kpis == {"headcount": 3}


def test_attrition_by_dimension_groups_correctly(sample_df):
    grouped = attrition_by_dimension(sample_df, "Department")
    engineering_row = grouped[grouped["Department"] == "Engineering"].iloc[0]
    assert engineering_row["attrition_rate_pct"] == 50.0
    assert engineering_row["headcount"] == 2


def test_attrition_drivers_returns_numeric_and_categorical(sample_df):
    drivers = attrition_drivers(sample_df)
    assert "numeric" in drivers and "categorical" in drivers
    feature_names = [d["feature"] for d in drivers["numeric"]]
    assert "JobSatisfaction" in feature_names


def test_apply_filters_categorical(sample_df):
    filtered = apply_filters(sample_df, {"Department": ["Sales"]})
    assert set(filtered["Department"]) == {"Sales"}


def test_apply_filters_numeric_range(sample_df):
    filtered = apply_filters(sample_df, {"YearsAtCompany": (0, 2)})
    assert filtered["YearsAtCompany"].max() <= 2
