"""load_application_logs is only exercised by scripts/run_lab04_incident_analysis.py
today, with no test asserting it loads the real dataset correctly - close that
gap the same way the other loaders are already proven against real data.
"""

from __future__ import annotations

from src.common.config import DEFAULT_SETTINGS_PATH, load_settings
from src.ingestion.loaders import load_application_logs


def test_load_application_logs_reads_the_real_dataset() -> None:
    settings = load_settings(DEFAULT_SETTINGS_PATH)
    application_logs = load_application_logs(settings.data.application_logs)
    assert len(application_logs) == 20_000
    assert set(application_logs.columns) == {"log_id", "application_module", "error_code"}
