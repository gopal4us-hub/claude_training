"""Privacy, security, and compliance helpers (DPDP Act alignment).

Implements data minimization (masking direct identifiers by default),
role-based access control gating, and append-only audit logging.
"""
import re
from datetime import datetime, timezone

import pandas as pd

from config import AUDIT_LOG_PATH, IDENTIFIER_COLUMNS, ROLES

ADMIN_ROLE = "Admin"


def is_identifier_column(column_name: str) -> bool:
    normalized = re.sub(r"[^a-z0-9]", "", column_name.lower())
    return any(normalized == re.sub(r"[^a-z0-9]", "", candidate) for candidate in IDENTIFIER_COLUMNS)


def mask_identifiers(df: pd.DataFrame, role: str) -> pd.DataFrame:
    """Remove direct-identifier columns unless the active role is Admin."""
    if role == ADMIN_ROLE:
        return df
    identifier_cols = [c for c in df.columns if is_identifier_column(c)]
    if not identifier_cols:
        return df
    return df.drop(columns=identifier_cols)


def can_view_raw_table(role: str) -> bool:
    return role in ("HR Manager", ADMIN_ROLE)


def validate_role(role: str) -> str:
    return role if role in ROLES else ROLES[0]


def audit_log(event: str, role: str, detail: str = "") -> None:
    """Append a single audit entry. Never writes free-text PII -- callers pass
    already-summarized detail strings."""
    timestamp = datetime.now(timezone.utc).isoformat()
    safe_detail = detail.replace("\n", " ").strip()
    line = f"{timestamp}\t{role}\t{event}\t{safe_detail}\n"
    with open(AUDIT_LOG_PATH, "a", encoding="utf-8") as log_file:
        log_file.write(line)


def read_audit_log(max_lines: int = 200) -> list[str]:
    if not AUDIT_LOG_PATH.exists():
        return []
    with open(AUDIT_LOG_PATH, "r", encoding="utf-8") as log_file:
        lines = log_file.readlines()
    return lines[-max_lines:]
