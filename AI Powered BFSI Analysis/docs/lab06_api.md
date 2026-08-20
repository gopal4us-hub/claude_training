# Lab 6 — High-Risk Transactions API

A read-only FastAPI service that serves Lab 3's already-audited risk-scoring
output, enriched with the minimum account/customer context an analyst needs
to triage a flagged transaction.

## Relationship to the rest of the pipeline

This is a **serving layer**, not a new detection decision. At startup it runs
the exact same pipeline the Lab 2/3 CLI scripts run —
`src.validation.run_data_quality.run_all_checks` followed by
`src.detection.risk_scoring.score_transactions` (`RISK_MODEL_VERSION`) — and
keeps the resulting high-risk frame in memory. It does not re-derive risk
logic and does not write a second audit record per request: the AI-generated
flag was already written to the append-only audit log when the underlying
model ran (or the next time the Lab 3 CLI script is run against this data).

**Known limitation:** there is no per-request API access log in this
capstone's scope. That is a distinct concern from audit-logging an AI
decision (which this endpoint does not duplicate) — it would be an
operational/security control (who queried what, when) and is left as a
documented gap rather than a silent omission.

Every endpoint is `GET` only. Nothing here can change customer, account, or
transaction state, so the CLAUDE.md human-in-the-loop requirement is
satisfied trivially: this surface only detects and explains — a human still
makes every decision downstream of it.

## Running it

```bash
uvicorn src.api.app:app --reload
```

Data loads once at startup (FastAPI `lifespan` hook). If loading or scoring
fails, the app still starts but every `/high-risk-transactions` call returns
`503` until it is restarted against valid data.

## Endpoints

### `GET /health`

Liveness check. Returns `{"status": "ok"}`.

### `GET /high-risk-transactions`

Query parameters:

| Param | Type | Default | Notes |
|---|---|---|---|
| `limit` | int | `api.default_page_size` (config) | Must be `>= 1`; rejected with `422` if it exceeds `api.max_page_size` (config) |
| `offset` | int | `0` | Must be `>= 0`; an offset past the end returns an empty page with the correct `total_count` |
| `min_risk_score` | float | none | `0`–`100`; narrows further than the model's own high-risk threshold, never widens it |

Response (`HighRiskTransactionsResponse`):

```json
{
  "items": [
    {
      "transaction_id": "TXN0000000146",
      "risk_score": 100.0,
      "reasons": ["unknown customer relationship (BR-001) - overridden to 100"],
      "masked_account_id": "XXXXXXXX3934",
      "account_status": "ACTIVE",
      "account_type": "SAVINGS",
      "customer_risk_category": null,
      "customer_kyc_status": null
    }
  ],
  "total_count": 133,
  "limit": 50,
  "offset": 0
}
```

Every item always carries `risk_score` **and** `reasons` together — CLAUDE.md
§5.1 forbids a bare score with no explanation. `customer_risk_category` /
`customer_kyc_status` are `null` for the subset of high-risk transactions
that are high-risk *because* they reference an unknown customer (BR-001) —
there is no customer row to enrich from, and that absence is itself part of
why the transaction was flagged. This is real, honest data, not a masking
artifact.

Invalid query parameters (e.g. `limit=0`, `min_risk_score=150`) are rejected
with FastAPI's standard `422` and a structured pydantic error body.

## Data minimization and masking (CLAUDE.md §3, §6, §8)

This is the first interface in the project that exposes customer/account
data beyond a CLI printout, so it's the first place the masking/RBAC/data-
minimization rules bite on a live surface. Two decisions were made
explicitly, with user sign-off, before implementation:

1. **Field exposure — risk-relevant only.** The response carries
   `account_status`, `account_type`, `customer_risk_category`, and
   `customer_kyc_status` — the minimum an analyst needs to triage a flagged
   transaction. `customer_name`, `city`, `state`, `occupation`,
   `annual_income_inr`, and both balance fields (`current_balance`,
   `available_balance`) are deliberately **never loaded or exposed** by this
   endpoint.
2. **Account ID — always masked, no unmask parameter.** `account_id` is
   never returned raw; `masked_account_id` keeps only the last 4 characters
   (`src.privacy.masking.mask_identifier`). There is **no** `?role=` or
   similar toggle to unmask it, because this project has no authentication
   system — an unmask parameter with nothing enforcing who may pass it would
   be a spoofable, false sense of control, worse than no control at all.
   Always-masked is the honest default until real auth/RBAC exists.

## Tests

- `tests/unit/test_masking.py` — `mask_identifier` boundary cases.
- `tests/unit/test_api_service.py` — enrichment/pagination logic against
  handcrafted fixtures (no real data dependency).
- `tests/unit/test_api_app.py` — startup-failure and 503 branches.
- `tests/integration/test_api.py` — the real app, real datasets, via
  FastAPI's `TestClient`: health check, pagination boundaries, `422`s,
  `min_risk_score` filtering, and a proof that `masked_account_id` never
  equals a raw `accounts.csv` account_id.

Full suite: 117 tests, 100% coverage on `src/`.
