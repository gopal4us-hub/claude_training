"""Typed loader for config/settings.yaml.

CLAUDE.md S4 requires thresholds and paths to live in config, never hardcoded in
logic. This module is the single place that reads settings.yaml and hands back a
validated, typed settings object.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import yaml
from pydantic import BaseModel

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SETTINGS_PATH = REPO_ROOT / "config" / "settings.yaml"


class DataPaths(BaseModel):
    customers: Path
    accounts: Path
    transactions: Path
    incidents: Path
    api_logs: Path
    application_logs: Path
    reference_data: Path
    test_cases: Path


class ValidationSettings(BaseModel):
    valid_currencies: list[str]
    reporting_period_end: datetime
    kyc_high_value_threshold: float


class RiskScoringSettings(BaseModel):
    risk_category_points: dict[str, float]
    kyc_status_points: dict[str, float]
    anomaly_flag_weight: float
    closed_account_activity_weight: float
    large_amount_threshold: float
    large_amount_weight: float
    kyc_high_value_weight: float
    cross_location_weight: float
    digital_channel_weight: float
    digital_channels: list[str]
    high_risk_threshold: float


class IncidentSettings(BaseModel):
    slow_api_threshold_ms: float
    http_5xx_min_status: int
    recurring_error_top_n: int


class QualitySettings(BaseModel):
    hotspot_top_n: int


class ApiSettings(BaseModel):
    default_page_size: int
    max_page_size: int


class Settings(BaseModel):
    data: DataPaths
    expected_outputs_dir: Path
    audit_log_path: Path
    validation: ValidationSettings
    risk_scoring: RiskScoringSettings
    incidents: IncidentSettings
    quality: QualitySettings
    api: ApiSettings

    def resolve(self, repo_root: Path = REPO_ROOT) -> "Settings":
        """Return a copy with every relative path resolved against ``repo_root``."""
        return Settings(
            data=DataPaths(
                customers=repo_root / self.data.customers,
                accounts=repo_root / self.data.accounts,
                transactions=repo_root / self.data.transactions,
                incidents=repo_root / self.data.incidents,
                api_logs=repo_root / self.data.api_logs,
                application_logs=repo_root / self.data.application_logs,
                reference_data=repo_root / self.data.reference_data,
                test_cases=repo_root / self.data.test_cases,
            ),
            expected_outputs_dir=repo_root / self.expected_outputs_dir,
            audit_log_path=repo_root / self.audit_log_path,
            validation=self.validation,
            risk_scoring=self.risk_scoring,
            incidents=self.incidents,
            quality=self.quality,
            api=self.api,
        )


def load_settings(path: Path = DEFAULT_SETTINGS_PATH) -> Settings:
    """Load and validate ``settings.yaml``, with all paths resolved to absolute.

    Raises:
        FileNotFoundError: if ``path`` does not exist.
        pydantic.ValidationError: if the YAML content violates the schema.
    """
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return Settings.model_validate(raw).resolve()
