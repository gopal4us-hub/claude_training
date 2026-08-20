from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.agents.gates import upload_gate
from app.api import services
from app.api.deps import correlation_id, db_session, require_governance_profile, session_id
from app.api.schemas import FileStatusResponse
from app.db.models import FileStatus, UploadedFile
from app.db.session import UPLOAD_DIR
from app.observability.audit_trail import record as audit_record
from app.observability.logging import get_logger
from app.security.file_validation import guess_mime_type
from app.security.sanitize import hash_bytes, safe_storage_path, sanitize_filename

router = APIRouter(prefix="/api/files", tags=["files"])
logger = get_logger(__name__)


def _to_response(db: Session, uploaded: UploadedFile) -> FileStatusResponse:
    summary = services.file_evidence_summary(db, uploaded)
    return FileStatusResponse(
        id=uploaded.id,
        original_filename=uploaded.original_filename,
        sanitized_filename=uploaded.sanitized_filename,
        extension=uploaded.extension,
        mime_type=uploaded.mime_type,
        size_bytes=uploaded.size_bytes,
        status=uploaded.status.value,
        status_reasons=uploaded.status_reasons or [],
        is_duplicate_of=uploaded.is_duplicate_of,
        uploaded_at=uploaded.uploaded_at.isoformat(),
        **summary,
    )


@router.post("", response_model=list[FileStatusResponse])
async def upload_files(
    files: list[UploadFile],
    sid: str = Depends(session_id),
    cid: str = Depends(correlation_id),
    db: Session = Depends(db_session),
):
    require_governance_profile(db, sid)

    existing = db.query(UploadedFile).filter(UploadedFile.session_id == sid).all()
    session_bytes_used = sum(f.size_bytes for f in existing)
    session_file_count = len(existing)
    hashes_seen = {f.content_hash: f.id for f in existing}

    responses: list[FileStatusResponse] = []
    for upload in files:
        content = await upload.read()
        extension = (upload.filename.rsplit(".", 1)[-1] if "." in upload.filename else "").lower()
        gate = upload_gate(upload.filename, extension, content, session_file_count, session_bytes_used)

        content_hash = hash_bytes(content)
        sanitized = sanitize_filename(upload.filename)
        file_id = content_hash

        is_duplicate_of = hashes_seen.get(content_hash)

        if gate.status == "blocked":
            record = UploadedFile(
                id=f"{content_hash}-{session_file_count}",
                session_id=sid,
                original_filename=upload.filename,
                sanitized_filename=sanitized,
                storage_path="",
                content_hash=content_hash,
                extension=extension,
                mime_type=guess_mime_type(extension),
                size_bytes=len(content),
                status=FileStatus.REJECTED,
                status_reasons=gate.reasons,
                is_duplicate_of=is_duplicate_of,
                uploaded_at=datetime.now(timezone.utc),
            )
            db.add(record)
            db.commit()
            audit_record(db, sid, cid, "file_rejected", {"filename": upload.filename, "reasons": gate.reasons})
            responses.append(_to_response(db, record))
            session_file_count += 1
            continue

        storage_path = safe_storage_path(UPLOAD_DIR, content_hash, sanitized)
        storage_path.parent.mkdir(parents=True, exist_ok=True)
        storage_path.write_bytes(content)

        record = UploadedFile(
            id=file_id,
            session_id=sid,
            original_filename=upload.filename,
            sanitized_filename=sanitized,
            storage_path=str(storage_path),
            content_hash=content_hash,
            extension=extension,
            mime_type=guess_mime_type(extension),
            size_bytes=len(content),
            status=FileStatus.VALIDATING,
            status_reasons=[],
            is_duplicate_of=is_duplicate_of,
            uploaded_at=datetime.now(timezone.utc),
        )
        db.add(record)
        db.commit()

        services.extract_and_persist(db, record)
        db.refresh(record)

        audit_record(db, sid, cid, "file_uploaded", {"filename": upload.filename, "status": record.status.value})

        hashes_seen[content_hash] = record.id
        session_file_count += 1
        session_bytes_used += len(content)
        responses.append(_to_response(db, record))

    return responses


@router.get("", response_model=list[FileStatusResponse])
def list_files(sid: str = Depends(session_id), db: Session = Depends(db_session)):
    files = db.query(UploadedFile).filter(UploadedFile.session_id == sid).order_by(UploadedFile.uploaded_at.asc()).all()
    return [_to_response(db, f) for f in files]


@router.get("/{file_id}/status", response_model=FileStatusResponse)
def get_file_status(file_id: str, sid: str = Depends(session_id), db: Session = Depends(db_session)):
    record = db.query(UploadedFile).filter(UploadedFile.id == file_id, UploadedFile.session_id == sid).first()
    if record is None:
        raise HTTPException(status_code=404, detail={"error_code": "file_not_found", "message": "file not found in this session"})
    return _to_response(db, record)
