"""Covers the app.py error-handling branches that the happy-path integration
tests never exercise: startup failure (lifespan) and the 503 response when
startup data never loaded.
"""

from __future__ import annotations

import asyncio
from unittest.mock import patch

import pytest
from fastapi import HTTPException

from src.api.app import app, get_high_risk_transactions, lifespan
from src.common.config import ApiSettings


def test_lifespan_sets_enriched_high_risk_to_none_on_startup_failure() -> None:
    async def _run() -> None:
        with patch("src.api.app.load_customers", side_effect=RuntimeError("boom")):
            async with lifespan(app):
                assert app.state.enriched_high_risk is None
                assert app.state.api_settings is not None

    asyncio.run(_run())


def test_get_high_risk_transactions_returns_503_when_data_unavailable() -> None:
    app.state.enriched_high_risk = None
    app.state.api_settings = ApiSettings(default_page_size=50, max_page_size=500)

    with pytest.raises(HTTPException) as exc_info:
        get_high_risk_transactions(offset=0, limit=None, min_risk_score=None)

    assert exc_info.value.status_code == 503
