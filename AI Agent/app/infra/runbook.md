# Runbook — Governed Financial Analysis Agent

## Status

**Deployment not performed: approved target or credentials unavailable.**
This build was scoped, per explicit user decision, to local-only operation —
no cloud target, container registry, or deployment credentials were provided
or configured. The artifacts below let an operator with an approved target
deploy this later; no URL is fabricated (CLAUDE.md section 15, step 8).

## Local run (no Docker)

Backend:
```
cd "AI Agent"
python -m venv .venv && source .venv/bin/activate
pip install -r app/requirements.txt
uvicorn app.api.main:app --reload --port 8000
```
Health checks: `curl localhost:8000/health/live`, `curl localhost:8000/health/ready`.

Frontend:
```
cd app/frontend
npm install
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000 npm run dev
```
Open http://localhost:3000.

## Local run (Docker Compose)

```
docker compose -f app/infra/docker-compose.yml up --build
```
API on http://localhost:8000, frontend on http://localhost:3000. SQLite data
persists in the `api_data` named volume (originals under `/srv/data/uploads`,
never overwritten — new uploads get a new content-hash path).

## Rollback

```
docker compose -f app/infra/docker-compose.yml down
```
This is a local stack with no external state; "rollback" is stop + redeploy
the previous image tag once this is pushed to a real environment.

## Monitoring

No hosted monitoring exists for a local-only deployment. Structured JSON logs
(`app/observability/logging.py`) are written to stdout of the `api` container/
process, tagged with a correlation ID per request — pipe to your log
aggregator of choice when an approved target exists. `GET /api/audit` exposes
the append-only audit trail per session for manual review.

## Owner / support

Set by the deploying team before any non-local promotion. Placeholder:
- Owner: (assign before deployment)
- Support contact: (assign before deployment)

## Decommission

Local: `docker compose down -v` removes the SQLite volume (irreversible —
confirm no evidence needs retention per the session's governance profile
retention policy first). No cloud resources exist to tear down in this build.
