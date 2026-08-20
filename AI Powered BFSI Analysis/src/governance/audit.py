"""Append-only audit logging for AI/rule-generated flags.

CLAUDE.md S5.4 / S7: every AI-generated flag, score, insight, or recommendation is
written to an append-only audit log with a timestamp, pseudonymized input
reference, rule/model version, output, and reason. Rule-based flags cite the rule
they came from (S5.2), so ``rule_id`` doubles as both the citation and the
"model/rule version" field for this deterministic rule engine.

Only the pseudonymous transaction_id is written - never customer_name or other
free-text PII (CLAUDE.md S8).
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

RULE_ENGINE_VERSION = "lab02-rules-v1"
RISK_MODEL_VERSION = "lab03-risk-scoring-v1"
INCIDENT_RULE_VERSION = "lab04-incident-rules-v1"
QUALITY_RULE_VERSION = "lab05-quality-rules-v1"


def append_audit_records(
    flagged: pd.DataFrame,
    audit_log_path: Path,
    rule_version: str = RULE_ENGINE_VERSION,
    id_column: str = "transaction_id",
) -> int:
    """Append one JSON line per flagged row to ``audit_log_path``.

    ``id_column`` names whichever pseudonymous identifier ``flagged`` carries
    (``transaction_id``, ``incident_id``, ``log_id``, ...) - never a raw
    customer name or other free-text PII (CLAUDE.md S8).

    Opens in append mode only - never truncates or rewrites existing history.
    Returns the number of records written.
    """
    audit_log_path.parent.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(tz=timezone.utc).isoformat()
    with audit_log_path.open("a", encoding="utf-8") as handle:
        for _, row in flagged.iterrows():
            record = {
                "timestamp": timestamp,
                "input_reference": row[id_column],
                "rule_id": row["rule_id"],
                "rule_version": rule_version,
                "reason": row["reason"],
                "reviewer_decision": None,
            }
            handle.write(json.dumps(record) + "\n")
    return len(flagged)
