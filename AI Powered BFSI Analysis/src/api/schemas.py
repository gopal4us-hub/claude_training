"""Response models for the Lab 6 FastAPI endpoint.

Every enriched transaction carries ``risk_score`` and ``reasons`` together -
CLAUDE.md S5.1 forbids shipping a bare score with no explanation.
"""

from __future__ import annotations

from pydantic import BaseModel


class EnrichedHighRiskTransaction(BaseModel):
    transaction_id: str
    risk_score: float
    reasons: list[str]
    masked_account_id: str
    account_status: str
    account_type: str
    # None for transactions flagged high-risk precisely because they reference
    # an unknown customer (BR-001) - there is no customer row to enrich from,
    # and that absence is itself part of why the transaction is high-risk.
    customer_risk_category: str | None
    customer_kyc_status: str | None


class HighRiskTransactionsResponse(BaseModel):
    items: list[EnrichedHighRiskTransaction]
    total_count: int
    limit: int
    offset: int
