from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.agents.narrative import answer_question
from app.agents.verifier import verify_answer
from app.api import services
from app.api.deps import correlation_id, db_session, require_governance_profile, session_id
from app.api.schemas import AnswerResponse, CitationResponse, QuestionRequest
from app.observability.audit_trail import record as audit_record

router = APIRouter(prefix="/api", tags=["questions"])


@router.post("/questions", response_model=AnswerResponse)
def post_question(
    body: QuestionRequest,
    sid: str = Depends(session_id),
    cid: str = Depends(correlation_id),
    db: Session = Depends(db_session),
):
    require_governance_profile(db, sid)
    facts = services.load_facts(db, sid)

    answer = answer_question(body.question, facts, body.entity, body.scenario)
    verified, issues = verify_answer(answer)

    audit_record(
        db, sid, cid, "question_answered",
        {"question": body.question, "status": answer.status, "verified": verified},
    )

    return AnswerResponse(
        status=answer.status,
        answer_text=answer.answer_text,
        citations=[CitationResponse(text=c.text) for c in answer.citations],
        formula=answer.formula,
        inputs=answer.inputs,
        validation_status=answer.validation_status,
        confidence=answer.confidence,
        missing=answer.missing,
        verified=verified,
        verification_issues=issues,
    )
