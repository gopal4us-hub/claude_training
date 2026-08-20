from decimal import Decimal

from app.finance.forecast import forecast_series


def test_forecast_requires_at_least_two_periods():
    result = forecast_series(["2025-Q1"], [Decimal("100")], horizon=1)
    assert result.status == "not_computable"


def test_naive_forecast_uses_last_value():
    periods = [f"2024-Q{i}" for i in range(1, 5)]
    values = [Decimal("100"), Decimal("110"), Decimal("120"), Decimal("130")]
    result = forecast_series(periods, values, horizon=2, method="naive")
    assert result.status == "computed"
    assert len(result.forecast) == 2
    assert result.forecast[0]["point_estimate"] == 130.0


def test_linear_trend_extrapolates_increasing_series():
    periods = [f"2024-Q{i}" for i in range(1, 5)]
    values = [Decimal("100"), Decimal("110"), Decimal("120"), Decimal("130")]
    result = forecast_series(periods, values, horizon=1, method="linear_trend")
    assert result.status == "computed"
    assert result.forecast[0]["point_estimate"] == 140.0


def test_backtest_reports_zero_folds_with_short_series():
    periods = ["2024-Q1", "2024-Q2"]
    values = [Decimal("100"), Decimal("110")]
    result = forecast_series(periods, values, horizon=1)
    assert result.backtest.folds == 0
    assert any("too few historical periods" in limitation for limitation in result.limitations)
