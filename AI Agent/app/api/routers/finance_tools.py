from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api import services
from app.api.deps import db_session, require_governance_profile, session_id
from app.api.schemas import (
    AnomalyRequest,
    AnomalyResponse,
    ForecastRequest,
    ForecastResponse,
    ForecastRowResponse,
    VarianceRequest,
    VarianceResponse,
)
from app.finance import canonical_model as cm
from app.finance.anomaly import detect_iqr_outliers, detect_mad_outliers
from app.finance.canonical_accounts import CANONICAL_ALIASES
from app.finance.forecast import forecast_series
from app.finance.variance import compute_variance

router = APIRouter(prefix="/api", tags=["finance-tools"])


@router.post("/variance", response_model=list[VarianceResponse])
def post_variance(body: VarianceRequest, sid: str = Depends(session_id), db: Session = Depends(db_session)):
    require_governance_profile(db, sid)
    facts = services.load_facts(db, sid)
    results = [
        compute_variance(facts, account, body.period, body.actual_scenario, body.baseline_scenario, body.entity)
        for account in CANONICAL_ALIASES
    ]
    return [
        VarianceResponse(
            account=r.account,
            period=r.period,
            actual_scenario=r.actual_scenario,
            baseline_scenario=r.baseline_scenario,
            actual_value=r.actual_value,
            baseline_value=r.baseline_value,
            absolute_variance=r.absolute_variance,
            percentage_variance=r.percentage_variance,
            direction_label=r.direction_label,
            status=r.status,
            missing=r.missing,
            actual_source=r.actual_source,
            baseline_source=r.baseline_source,
        )
        for r in results
        if r.status != "blocked"
    ]


@router.post("/forecast", response_model=ForecastResponse)
def post_forecast(body: ForecastRequest, sid: str = Depends(session_id), db: Session = Depends(db_session)):
    require_governance_profile(db, sid)
    facts = services.load_facts(db, sid)

    matching = [f for f in facts if f.canonical_account == body.canonical_account and f.scenario == body.scenario and (body.entity is None or f.entity == body.entity)]
    if not matching:
        raise HTTPException(status_code=422, detail={"error_code": "no_series", "message": f"no data found for account '{body.canonical_account}'"})

    by_period: dict[str, Decimal] = {}
    for f in matching:
        by_period[f.period] = f.amount
    periods = sorted(by_period)
    values = [by_period[p] for p in periods]

    result = forecast_series(periods, values, body.horizon, body.method, body.season_length)
    return ForecastResponse(
        method=result.method,
        baseline_method=result.baseline_method,
        training_periods=result.training_periods,
        horizon=result.horizon,
        forecast=[ForecastRowResponse(**row) for row in result.forecast],
        backtest_mae=result.backtest.mae,
        backtest_mape=result.backtest.mape,
        backtest_folds=result.backtest.folds,
        limitations=result.limitations,
        status=result.status,
    )


@router.post("/anomalies", response_model=list[AnomalyResponse])
def post_anomalies(body: AnomalyRequest, sid: str = Depends(session_id), db: Session = Depends(db_session)):
    require_governance_profile(db, sid)
    facts = services.load_facts(db, sid)

    matching = [f for f in facts if f.canonical_account == body.canonical_account and f.scenario == body.scenario and (body.entity is None or f.entity == body.entity)]
    if not matching:
        return []

    matching.sort(key=lambda f: f.period)
    periods = [f.period for f in matching]
    values = [float(f.amount) for f in matching]
    sources = [f.source_locator() for f in matching]

    candidates = detect_mad_outliers(body.canonical_account, periods, values, sources) + detect_iqr_outliers(
        body.canonical_account, periods, values, sources
    )
    return [AnomalyResponse(**vars(c)) for c in candidates]
