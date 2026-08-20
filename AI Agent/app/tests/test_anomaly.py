from app.finance.anomaly import detect_iqr_outliers, detect_mad_outliers


def test_mad_detects_obvious_outlier():
    periods = ["2024-Q1", "2024-Q2", "2024-Q3", "2024-Q4", "2025-Q1"]
    values = [100, 105, 98, 102, 500]
    sources = [f"file.xlsx/{p}" for p in periods]
    candidates = detect_mad_outliers("revenue", periods, values, sources)
    assert len(candidates) == 1
    assert candidates[0].period == "2025-Q1"
    assert candidates[0].status == "review_required"


def test_mad_no_outliers_on_stable_series():
    periods = ["2024-Q1", "2024-Q2", "2024-Q3", "2024-Q4", "2025-Q1"]
    values = [100, 101, 99, 100, 102]
    sources = [f"file.xlsx/{p}" for p in periods]
    candidates = detect_mad_outliers("revenue", periods, values, sources)
    assert candidates == []


def test_min_sample_size_guard():
    periods = ["2024-Q1", "2024-Q2"]
    values = [100, 5000]
    sources = ["a", "b"]
    assert detect_mad_outliers("revenue", periods, values, sources) == []
    assert detect_iqr_outliers("revenue", periods, values, sources) == []


def test_iqr_detects_outlier():
    periods = ["2024-Q1", "2024-Q2", "2024-Q3", "2024-Q4", "2025-Q1", "2025-Q2"]
    values = [100, 102, 98, 101, 99, 1000]
    sources = [f"file.xlsx/{p}" for p in periods]
    candidates = detect_iqr_outliers("revenue", periods, values, sources)
    assert any(c.period == "2025-Q2" for c in candidates)
