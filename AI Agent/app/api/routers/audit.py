from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import db_session, session_id
from app.api.schemas import AuditEntryResponse
from app.observability.audit_trail import list_for_session

router = APIRouter(prefix="/api/audit", tags=["audit"])


@router.get("", response_model=list[AuditEntryResponse])
def get_audit_trail(sid: str = Depends(session_id), db: Session = Depends(db_session)):
    entries = list_for_session(db, sid)
    return [
        AuditEntryResponse(
            timestamp=e.timestamp.isoformat(),
            action=e.action,
            actor=e.actor,
            correlation_id=e.correlation_id,
            detail=e.detail,
        )
        for e in entries
    ]
