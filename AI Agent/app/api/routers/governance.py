from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import correlation_id, db_session, session_id
from app.api.schemas import GovernanceProfileResponse, GovernanceProfileSelectRequest
from app.db.models import GovernanceProfile
from app.governance.profiles import load_policy_profiles
from app.observability.audit_trail import record as audit_record

router = APIRouter(prefix="/api/governance", tags=["governance"])


@router.get("/profiles")
def list_profiles():
    profiles = load_policy_profiles()
    return [{"profile_key": key, **value} for key, value in profiles.items()]


@router.post("/profile", response_model=GovernanceProfileResponse)
def select_profile(
    body: GovernanceProfileSelectRequest,
    sid: str = Depends(session_id),
    cid: str = Depends(correlation_id),
    db: Session = Depends(db_session),
):
    profiles = load_policy_profiles()
    if body.profile_key not in profiles:
        raise HTTPException(status_code=422, detail={"error_code": "unknown_profile", "message": f"'{body.profile_key}' is not a configured profile"})

    existing = db.query(GovernanceProfile).filter(GovernanceProfile.session_id == sid).first()
    now = datetime.now(timezone.utc)
    if existing:
        existing.profile_key = body.profile_key
        existing.selected_at = now
    else:
        existing = GovernanceProfile(session_id=sid, profile_key=body.profile_key, selected_at=now)
        db.add(existing)
    db.commit()

    audit_record(db, sid, cid, "governance_profile_selected", {"profile_key": body.profile_key})

    return GovernanceProfileResponse(
        profile_key=body.profile_key,
        label=profiles[body.profile_key]["label"],
        selected_at=now.isoformat(),
    )


@router.get("/profile", response_model=GovernanceProfileResponse)
def get_current_profile(sid: str = Depends(session_id), db: Session = Depends(db_session)):
    existing = db.query(GovernanceProfile).filter(GovernanceProfile.session_id == sid).first()
    if existing is None:
        raise HTTPException(status_code=404, detail={"error_code": "no_profile_selected", "message": "no governance profile selected for this session"})
    profiles = load_policy_profiles()
    return GovernanceProfileResponse(
        profile_key=existing.profile_key,
        label=profiles.get(existing.profile_key, {}).get("label", existing.profile_key),
        selected_at=existing.selected_at.isoformat(),
    )
