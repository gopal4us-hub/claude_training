"""Append-only audit log, surfaced on the Audit Trail page."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.db.models import AuditEntry


def record(
    db: Session,
    session_id: str,
    correlation_id: str,
    action: str,
    detail: dict,
    actor: str = "system",
) -> AuditEntry:
    entry = AuditEntry(
        session_id=session_id,
        correlation_id=correlation_id,
        timestamp=datetime.now(timezone.utc),
        action=action,
        actor=actor,
        detail=detail,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def list_for_session(db: Session, session_id: str) -> list[AuditEntry]:
    return (
        db.query(AuditEntry)
        .filter(AuditEntry.session_id == session_id)
        .order_by(AuditEntry.timestamp.asc())
        .all()
    )
