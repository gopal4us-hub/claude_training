from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.agents.orchestrator import run_analysis
from app.api import services
from app.api.deps import correlation_id, db_session, require_governance_profile, session_id
from app.api.schemas import (
    AnalysisRequest,
    AnalysisResponse,
    GateResponse,
    KpiInputResponse,
    KpiResponse,
    ReconciliationResponse,
)
from app.db.models import AnalysisRun
from app.observability.audit_trail import record as audit_record

router = APIRouter(prefix="/api", tags=["analysis"])


def _kpi_to_response(kpi) -> KpiResponse:
    return KpiResponse(
        key=kpi.key,
        label=kpi.label,
        formula=kpi.formula,
        period=kpi.period,
        scenario=kpi.scenario,
        currency=kpi.currency,
        unit=kpi.unit,
        value=kpi.value,
        status=kpi.status,
        rounding=kpi.rounding,
        inputs=[KpiInputResponse(name=i.name, account=i.canonical_account, value=i.value, source=i.source_locator) for i in kpi.inputs],
        missing=kpi.missing,
        registry_version=kpi.registry_version,
    )


def _reconciliation_to_response(check) -> ReconciliationResponse:
    return ReconciliationResponse(
        name=check.name, status=check.status, detail=check.detail, difference=check.difference, sources=check.sources
    )


@router.post("/analysis", response_model=AnalysisResponse)
def post_analysis(
    body: AnalysisRequest,
    sid: str = Depends(session_id),
    cid: str = Depends(correlation_id),
    db: Session = Depends(db_session),
):
    require_governance_profile(db, sid)

    facts = services.load_facts(db, sid)
    if not facts:
        raise HTTPException(
            status_code=422,
            detail={"error_code": "no_evidence", "message": "no validated facts are available for this session; upload and validate files first"},
        )

    result = run_analysis(facts, body.period, body.prior_period, body.entity)

    run_id = uuid.uuid4().hex
    response = AnalysisResponse(
        id=run_id,
        period=result.period,
        prior_period=result.prior_period,
        entity=result.entity,
        kpis=[_kpi_to_response(k) for k in result.kpis],
        reconciliation=[_reconciliation_to_response(c) for c in result.reconciliation],
        validation_status=result.validation_status,
        gate_results=[GateResponse(gate=g.gate, status=g.status, reasons=g.reasons) for g in result.gate_results],
        cross_file_conflicts=result.cross_file_conflicts,
        created_at=datetime.now(timezone.utc).isoformat(),
    )

    db.add(AnalysisRun(
        id=run_id,
        session_id=sid,
        created_at=datetime.now(timezone.utc),
        validation_status=result.validation_status,
        result_json=response.model_dump(),
    ))
    db.commit()

    audit_record(db, sid, cid, "analysis_run", {"analysis_id": run_id, "period": body.period, "validation_status": result.validation_status})

    return response


@router.get("/results/{analysis_id}", response_model=AnalysisResponse)
def get_results(analysis_id: str, sid: str = Depends(session_id), db: Session = Depends(db_session)):
    run = db.query(AnalysisRun).filter(AnalysisRun.id == analysis_id, AnalysisRun.session_id == sid).first()
    if run is None:
        raise HTTPException(status_code=404, detail={"error_code": "analysis_not_found", "message": "analysis run not found in this session"})
    return AnalysisResponse(**run.result_json)
