"""Lab 6 capstone: read-only FastAPI endpoint serving high-risk transactions
enriched with masked account/customer context.

GET-only - no endpoint here can change customer/account/transaction state,
so human-in-the-loop (CLAUDE.md prime directive) is satisfied trivially:
this surface only detects and explains, a human still makes every decision
downstream of it.

Run with: uvicorn src.api.app:app --reload
"""

from __future__ import annotations

import math
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, HTTPException, Query

from src.api.schemas import EnrichedHighRiskTransaction, HighRiskTransactionsResponse
from src.api.service import build_enriched_high_risk_frame, paginate
from src.common.config import DEFAULT_SETTINGS_PATH, ApiSettings, load_settings
from src.common.logging import get_logger
from src.ingestion.loaders import load_accounts, load_customers, load_transactions
from src.validation.run_data_quality import run_all_checks

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = load_settings(DEFAULT_SETTINGS_PATH)
    try:
        customers = load_customers(settings.data.customers)
        accounts = load_accounts(settings.data.accounts)
        transactions = load_transactions(settings.data.transactions)
        anomaly_flags = run_all_checks(transactions, accounts, customers, settings)
        enriched = build_enriched_high_risk_frame(
            transactions, accounts, customers, anomaly_flags, settings.risk_scoring
        )
    except Exception:
        logger.exception("startup data load failed")
        app.state.enriched_high_risk = None
        app.state.api_settings = settings.api
        yield
        return

    logger.info("loaded enriched high-risk transactions", extra={"row_count": len(enriched)})
    app.state.enriched_high_risk = enriched
    app.state.api_settings = settings.api
    yield


app = FastAPI(
    title="BFSI High-Risk Transactions API",
    description=(
        "Read-only capstone endpoint (Lab 6): serves Lab 2/3's already-audited "
        "risk-scoring output, enriched with masked account/customer context. "
        "Detects and explains only - no endpoint changes state."
    ),
    lifespan=lifespan,
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/high-risk-transactions", response_model=HighRiskTransactionsResponse)
def get_high_risk_transactions(
    offset: int = Query(0, ge=0),
    limit: int | None = Query(None, ge=1),
    min_risk_score: float | None = Query(None, ge=0, le=100),
) -> HighRiskTransactionsResponse:
    enriched = app.state.enriched_high_risk
    if enriched is None:
        raise HTTPException(status_code=503, detail="high-risk transaction data is unavailable")

    api_settings: ApiSettings = app.state.api_settings
    effective_limit = limit if limit is not None else api_settings.default_page_size
    if effective_limit > api_settings.max_page_size:
        raise HTTPException(
            status_code=422,
            detail=f"limit must not exceed {api_settings.max_page_size}",
        )

    frame = enriched
    if min_risk_score is not None:
        frame = frame.loc[frame["risk_score"] >= min_risk_score]

    page, total_count = paginate(frame, effective_limit, offset)
    # NaN (e.g. customer_risk_category/kyc_status for BR-001 unknown-customer
    # rows, which have no matching customer to enrich from) must become
    # None, not the float nan pydantic would otherwise reject. DataFrame.where
    # doesn't reliably substitute None into pandas' string-dtype columns, so
    # sanitize the plain dicts directly instead.
    records = [
        {key: (None if isinstance(value, float) and math.isnan(value) else value) for key, value in row.items()}
        for row in page.to_dict(orient="records")
    ]
    items = [EnrichedHighRiskTransaction(**row) for row in records]
    return HighRiskTransactionsResponse(
        items=items, total_count=total_count, limit=effective_limit, offset=offset
    )
