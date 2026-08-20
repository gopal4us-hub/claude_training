from __future__ import annotations

from pydantic import BaseModel


class ErrorResponse(BaseModel):
    error_code: str
    message: str
    correlation_id: str | None = None


class GovernanceProfileSelectRequest(BaseModel):
    profile_key: str


class GovernanceProfileResponse(BaseModel):
    profile_key: str
    label: str
    selected_at: str | None = None


class FileStatusResponse(BaseModel):
    id: str
    original_filename: str
    sanitized_filename: str
    extension: str
    mime_type: str
    size_bytes: int
    status: str
    status_reasons: list[str]
    is_duplicate_of: str | None
    uploaded_at: str
    extraction_quality: str | None = None
    statement_types: list[str] = []
    periods: list[str] = []
    entities: list[str] = []
    currencies: list[str] = []


class KpiInputResponse(BaseModel):
    name: str
    account: str
    value: str
    source: str


class KpiResponse(BaseModel):
    key: str
    label: str
    formula: str
    period: str
    scenario: str
    currency: str | None
    unit: str | None
    value: str | None
    status: str
    rounding: str
    inputs: list[KpiInputResponse]
    missing: list[str]
    registry_version: str


class ReconciliationResponse(BaseModel):
    name: str
    status: str
    detail: str
    difference: str | None
    sources: list[str] | None


class GateResponse(BaseModel):
    gate: str
    status: str
    reasons: list[str]


class AnalysisRequest(BaseModel):
    period: str
    prior_period: str | None = None
    entity: str | None = None


class AnalysisResponse(BaseModel):
    id: str
    period: str
    prior_period: str | None
    entity: str | None
    kpis: list[KpiResponse]
    reconciliation: list[ReconciliationResponse]
    validation_status: str
    gate_results: list[GateResponse]
    cross_file_conflicts: list[str]
    created_at: str


class VarianceRequest(BaseModel):
    period: str
    actual_scenario: str = "actual"
    baseline_scenario: str = "budget"
    entity: str | None = None


class VarianceResponse(BaseModel):
    account: str
    period: str
    actual_scenario: str
    baseline_scenario: str
    actual_value: str | None
    baseline_value: str | None
    absolute_variance: str | None
    percentage_variance: str | None
    direction_label: str
    status: str
    missing: list[str]
    actual_source: str | None
    baseline_source: str | None


class ForecastRequest(BaseModel):
    canonical_account: str
    horizon: int
    method: str = "seasonal_naive"
    season_length: int | None = None
    entity: str | None = None
    scenario: str = "actual"


class ForecastRowResponse(BaseModel):
    period_offset: int
    point_estimate: float
    lower_80pct: float
    upper_80pct: float


class ForecastResponse(BaseModel):
    method: str
    baseline_method: str
    training_periods: list[str]
    horizon: int
    forecast: list[ForecastRowResponse]
    backtest_mae: float | None
    backtest_mape: float | None
    backtest_folds: int
    limitations: list[str]
    status: str


class AnomalyRequest(BaseModel):
    canonical_account: str
    entity: str | None = None
    scenario: str = "actual"


class AnomalyResponse(BaseModel):
    account: str
    period: str
    value: float
    method: str
    magnitude: float
    reason: str
    confidence: str
    source: str
    status: str


class QuestionRequest(BaseModel):
    question: str
    entity: str | None = None
    scenario: str = "actual"


class CitationResponse(BaseModel):
    text: str


class AnswerResponse(BaseModel):
    status: str
    answer_text: str
    citations: list[CitationResponse]
    formula: str | None
    inputs: list[dict]
    validation_status: str
    confidence: str
    missing: list[str]
    verified: bool
    verification_issues: list[str]


class ExportRequest(BaseModel):
    analysis_id: str
    human_reviewed: bool


class ExportResponse(BaseModel):
    filename: str
    download_url: str


class AuditEntryResponse(BaseModel):
    timestamp: str
    action: str
    actor: str
    correlation_id: str
    detail: dict


class FactResponse(BaseModel):
    entity: str
    statement_type: str
    account: str
    canonical_account: str | None
    period: str
    scenario: str
    currency: str
    unit: str
    amount: str
    source_filename: str
    sheet_or_page: str
    cell_or_row: str
