"""Deterministic forecasting with rolling-origin backtesting (CLAUDE.md section 6.3).

Only naive/seasonal-naive/linear-trend statistical baselines are used - no
LLM involvement, and no exogenous assumption is invented. The caller must
supply the target series, horizon, and (for seasonal methods) a season
length; these come from explicit user selection or from what is present in
the uploaded files, never guessed here.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

Number = float  # forecasting math uses floats deliberately; see note below.
# NOTE: unlike the KPI/reconciliation engine, forecasting uses floating point
# for statistical computation (means, regression). This is a scoped exception
# because forecasts are explicitly presented as estimates with prediction
# intervals, not as exact accounting figures.


@dataclass
class BacktestMetrics:
    mae: float | None
    mape: float | None
    folds: int


@dataclass
class ForecastResult:
    method: str
    baseline_method: str
    training_periods: list[str]
    horizon: int
    forecast: list[dict]  # [{period_offset, point_estimate, lower, upper}]
    backtest: BacktestMetrics
    limitations: list[str]
    status: str


def _naive(values: list[float], horizon: int) -> list[float]:
    return [values[-1]] * horizon


def _seasonal_naive(values: list[float], horizon: int, season_length: int) -> list[float]:
    if len(values) < season_length:
        return _naive(values, horizon)
    out = []
    for h in range(horizon):
        out.append(values[-season_length + (h % season_length)])
    return out


def _linear_trend(values: list[float], horizon: int) -> list[float]:
    n = len(values)
    xs = list(range(n))
    mean_x = sum(xs) / n
    mean_y = sum(values) / n
    denom = sum((x - mean_x) ** 2 for x in xs) or 1.0
    slope = sum((xs[i] - mean_x) * (values[i] - mean_y) for i in range(n)) / denom
    intercept = mean_y - slope * mean_x
    return [intercept + slope * (n + h) for h in range(horizon)]


_METHODS = {
    "naive": lambda values, horizon, season_length: _naive(values, horizon),
    "seasonal_naive": lambda values, horizon, season_length: _seasonal_naive(values, horizon, season_length or 1),
    "linear_trend": lambda values, horizon, season_length: _linear_trend(values, horizon),
}


def _mae(actual: list[float], predicted: list[float]) -> float:
    return sum(abs(a - p) for a, p in zip(actual, predicted)) / len(actual)


def _mape(actual: list[float], predicted: list[float]) -> float | None:
    pairs = [(a, p) for a, p in zip(actual, predicted) if a != 0]
    if not pairs:
        return None
    return sum(abs((a - p) / a) for a, p in pairs) / len(pairs) * 100


def _rolling_origin_backtest(values: list[float], method: str, season_length: int | None, min_train: int = 3) -> BacktestMetrics:
    if len(values) <= min_train:
        return BacktestMetrics(mae=None, mape=None, folds=0)
    errors_actual: list[float] = []
    errors_pred: list[float] = []
    for split in range(min_train, len(values)):
        train = values[:split]
        actual_next = values[split]
        pred_next = _METHODS[method](train, 1, season_length)[0]
        errors_actual.append(actual_next)
        errors_pred.append(pred_next)
    return BacktestMetrics(mae=_mae(errors_actual, errors_pred), mape=_mape(errors_actual, errors_pred), folds=len(errors_actual))


def forecast_series(
    periods: list[str],
    values: list[Decimal],
    horizon: int,
    method: str = "seasonal_naive",
    season_length: int | None = None,
) -> ForecastResult:
    limitations = []
    if len(values) < 2:
        return ForecastResult(
            method=method,
            baseline_method="naive",
            training_periods=periods,
            horizon=horizon,
            forecast=[],
            backtest=BacktestMetrics(None, None, 0),
            limitations=["fewer than 2 historical periods supplied; forecast not computable"],
            status="not_computable",
        )

    float_values = [float(v) for v in values]

    baseline_backtest = _rolling_origin_backtest(float_values, "naive", season_length)
    candidate_method = method if method in _METHODS else "naive"
    candidate_backtest = _rolling_origin_backtest(float_values, candidate_method, season_length)

    if candidate_method == "seasonal_naive" and (not season_length or len(float_values) < season_length):
        limitations.append("insufficient history for seasonal_naive; fell back to naive within backtest")

    point_estimates = _METHODS[candidate_method](float_values, horizon, season_length)

    residual_std = 0.0
    if candidate_backtest.mae is not None:
        residual_std = candidate_backtest.mae

    forecast_rows = []
    for h, point in enumerate(point_estimates, start=1):
        forecast_rows.append(
            {
                "period_offset": h,
                "point_estimate": round(point, 4),
                "lower_80pct": round(point - 1.28 * residual_std, 4),
                "upper_80pct": round(point + 1.28 * residual_std, 4),
            }
        )

    if candidate_backtest.folds == 0:
        limitations.append("too few historical periods for a rolling-origin backtest; prediction interval is unvalidated")
    if candidate_backtest.mae is not None and baseline_backtest.mae is not None and candidate_backtest.mae > baseline_backtest.mae:
        limitations.append(
            f"selected method's backtest MAE ({candidate_backtest.mae:.4f}) is worse than the naive baseline "
            f"({baseline_backtest.mae:.4f}); consider using the naive baseline instead"
        )

    return ForecastResult(
        method=candidate_method,
        baseline_method="naive",
        training_periods=periods,
        horizon=horizon,
        forecast=forecast_rows,
        backtest=candidate_backtest,
        limitations=limitations,
        status="computed",
    )
