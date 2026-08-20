from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api import services
from app.api.deps import db_session, session_id
from app.api.schemas import FactResponse

router = APIRouter(prefix="/api/facts", tags=["facts"])


@router.get("", response_model=list[FactResponse])
def list_facts(sid: str = Depends(session_id), db: Session = Depends(db_session)):
    facts = services.load_facts(db, sid)
    return [
        FactResponse(
            entity=f.entity,
            statement_type=f.statement_type,
            account=f.account,
            canonical_account=f.canonical_account,
            period=f.period,
            scenario=f.scenario,
            currency=f.currency,
            unit=f.unit,
            amount=str(f.amount),
            source_filename=f.source_filename,
            sheet_or_page=f.sheet_or_page,
            cell_or_row=f.cell_or_row,
        )
        for f in facts
    ]
