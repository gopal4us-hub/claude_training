from __future__ import annotations

from fastapi import Header, HTTPException

from app.db.session import get_session
from app.governance.profiles import profile_exists
from app.observability.logging import new_correlation_id


def db_session():
    session = get_session()
    try:
        yield session
    finally:
        session.close()


def session_id(x_session_id: str = Header(..., alias="X-Session-Id")) -> str:
    if not x_session_id or len(x_session_id) > 128:
        raise HTTPException(status_code=422, detail={"error_code": "invalid_session_id", "message": "X-Session-Id header is required"})
    return x_session_id


def correlation_id(x_correlation_id: str | None = Header(None, alias="X-Correlation-Id")) -> str:
    return x_correlation_id or new_correlation_id()


def require_governance_profile(db, sid: str) -> None:
    from app.db.models import GovernanceProfile

    profile = db.query(GovernanceProfile).filter(GovernanceProfile.session_id == sid).first()
    if profile is None:
        raise HTTPException(
            status_code=428,
            detail={
                "error_code": "governance_profile_not_selected",
                "message": "A region/policy profile must be selected before processing data (CLAUDE.md section 9). "
                "POST /api/governance/profile first.",
            },
        )
    if not profile_exists(profile.profile_key):
        raise HTTPException(
            status_code=409,
            detail={"error_code": "unknown_governance_profile", "message": f"profile '{profile.profile_key}' is not configured"},
        )
