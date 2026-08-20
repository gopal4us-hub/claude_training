"""Upload gate checks: allowlist, size limits, signature validation (CLAUDE.md section 4/5.1)."""
from __future__ import annotations

from dataclasses import dataclass, field

ALLOWED_EXTENSIONS = {"xlsx", "xls", "csv", "pdf"}
OPTIONAL_EXTENSIONS = {"docx", "txt"}  # enabled only when policy allows

MAX_FILE_SIZE_BYTES = 25 * 1024 * 1024
MAX_SESSION_SIZE_BYTES = 200 * 1024 * 1024
MAX_FILES_PER_SESSION = 20

_SIGNATURES = {
    "xlsx": (b"PK\x03\x04",),
    "xls": (b"\xd0\xcf\x11\xe0",),
    "pdf": (b"%PDF-",),
    "csv": (),  # plain text, no binary signature to check
    "docx": (b"PK\x03\x04",),
    "txt": (),
}

_MIME_TYPES = {
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "xls": "application/vnd.ms-excel",
    "csv": "text/csv",
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "txt": "text/plain",
}


@dataclass
class ValidationResult:
    status: str  # passed, warning, blocked
    reasons: list[str] = field(default_factory=list)
    mime_type: str = ""


def guess_mime_type(extension: str) -> str:
    return _MIME_TYPES.get(extension.lower(), "application/octet-stream")


def validate_upload(
    filename: str,
    extension: str,
    content: bytes,
    session_file_count: int,
    session_bytes_used: int,
    allow_optional_extensions: bool = False,
) -> ValidationResult:
    reasons: list[str] = []
    ext = extension.lower()

    allowed = ALLOWED_EXTENSIONS | (OPTIONAL_EXTENSIONS if allow_optional_extensions else set())
    if ext not in allowed:
        reasons.append(f"extension '.{ext}' is not on the allowlist")
        return ValidationResult(status="blocked", reasons=reasons)

    if len(content) == 0:
        reasons.append("file is empty")
    if len(content) > MAX_FILE_SIZE_BYTES:
        reasons.append(f"file exceeds per-file limit of {MAX_FILE_SIZE_BYTES} bytes")
    if session_bytes_used + len(content) > MAX_SESSION_SIZE_BYTES:
        reasons.append(f"session would exceed limit of {MAX_SESSION_SIZE_BYTES} bytes")
    if session_file_count + 1 > MAX_FILES_PER_SESSION:
        reasons.append(f"session would exceed limit of {MAX_FILES_PER_SESSION} files")

    signatures = _SIGNATURES.get(ext, ())
    if signatures and not any(content.startswith(sig) for sig in signatures):
        reasons.append(f"file content signature does not match expected type for '.{ext}'")

    if reasons:
        return ValidationResult(status="blocked", reasons=reasons, mime_type=guess_mime_type(ext))
    return ValidationResult(status="passed", reasons=[], mime_type=guess_mime_type(ext))
