"""Filename sanitization, immutable ID generation, and path-traversal prevention."""
from __future__ import annotations

import hashlib
import re
import unicodedata

_UNSAFE_CHARS = re.compile(r"[^A-Za-z0-9._-]")


def sanitize_filename(name: str) -> str:
    """Strip path components and unsafe characters; never allow traversal."""
    name = unicodedata.normalize("NFKC", name)
    name = name.replace("\\", "/").split("/")[-1]  # drop any directory components
    name = name.lstrip(".")  # avoid dotfiles / ".." remnants
    name = _UNSAFE_CHARS.sub("_", name)
    return name[:255] or "unnamed"


def hash_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def safe_storage_path(upload_dir, content_hash: str, sanitized_filename: str):
    """Resolve a storage path under upload_dir keyed by hash; refuses to escape upload_dir."""
    from pathlib import Path

    upload_dir = Path(upload_dir).resolve()
    candidate = (upload_dir / content_hash[:2] / content_hash / sanitized_filename).resolve()
    if upload_dir not in candidate.parents:
        raise ValueError("Resolved storage path escapes upload directory")
    return candidate
