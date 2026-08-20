from __future__ import annotations

import os

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.agents.gates import export_gate
from app.api.deps import correlation_id, db_session, require_governance_profile, session_id
from app.api.schemas import ExportRequest, ExportResponse
from app.db.models import AnalysisRun
from app.db.session import DATA_DIR
from app.observability.audit_trail import record as audit_record
from app.security.sanitize import sanitize_filename
from app.tools.export_tool import export_kpi_report_xlsx

router = APIRouter(prefix="/api/exports", tags=["exports"])
EXPORT_DIR = DATA_DIR / "exports"
EXPORT_DIR.mkdir(parents=True, exist_ok=True)


@router.post("", response_model=ExportResponse)
def post_export(
    body: ExportRequest,
    sid: str = Depends(session_id),
    cid: str = Depends(correlation_id),
    db: Session = Depends(db_session),
):
    require_governance_profile(db, sid)

    gate = export_gate(body.human_reviewed)
    if gate.status == "blocked":
        raise HTTPException(status_code=428, detail={"error_code": "export_blocked", "message": "; ".join(gate.reasons)})

    run = db.query(AnalysisRun).filter(AnalysisRun.id == body.analysis_id, AnalysisRun.session_id == sid).first()
    if run is None:
        raise HTTPException(status_code=404, detail={"error_code": "analysis_not_found", "message": "analysis run not found in this session"})

    filename = sanitize_filename(f"kpi_report_{body.analysis_id}.xlsx")
    output_path = EXPORT_DIR / sid / filename
    export_kpi_report_xlsx(run.result_json["kpis"], run.result_json["reconciliation"], str(output_path), synthetic=True)

    audit_record(db, sid, cid, "export_created", {"analysis_id": body.analysis_id, "filename": filename})

    return ExportResponse(filename=filename, download_url=f"/api/exports/{filename}/download?session_id={sid}")


@router.get("/{filename}/download")
def download_export(filename: str, session_id: str, db: Session = Depends(db_session)):
    safe_name = sanitize_filename(filename)
    path = EXPORT_DIR / session_id / safe_name
    if not path.exists() or EXPORT_DIR.resolve() not in path.resolve().parents:
        raise HTTPException(status_code=404, detail={"error_code": "export_not_found", "message": "export not found"})
    return FileResponse(path, filename=safe_name, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
