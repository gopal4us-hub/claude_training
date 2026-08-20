"""Unit tests for src.governance.audit - the append-only governance log
CLAUDE.md S5.4/S7/S8 treats as non-negotiable: never truncates, never
carries a reviewer decision at write time (human-in-the-loop gate), and
never leaks a field beyond the five documented ones (never raw PII).
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from src.governance.audit import append_audit_records

DOCUMENTED_FIELDS = {
    "timestamp",
    "input_reference",
    "rule_id",
    "rule_version",
    "reason",
    "reviewer_decision",
}


def _flagged(id_column: str = "transaction_id") -> pd.DataFrame:
    return pd.DataFrame(
        {
            id_column: ["T1", "T2"],
            "rule_id": ["RULE-A", "RULE-B"],
            "reason": ["reason A", "reason B"],
        }
    )


class TestAppendAuditRecords:
    def test_returns_number_of_records_written(self, tmp_path: Path) -> None:
        audit_log_path = tmp_path / "audit.jsonl"
        written = append_audit_records(_flagged(), audit_log_path, rule_version="test-v1")
        assert written == 2

    def test_appends_without_truncating_existing_history(self, tmp_path: Path) -> None:
        audit_log_path = tmp_path / "audit.jsonl"
        append_audit_records(_flagged(), audit_log_path, rule_version="test-v1")
        append_audit_records(_flagged(), audit_log_path, rule_version="test-v2")

        lines = audit_log_path.read_text(encoding="utf-8").splitlines()
        assert len(lines) == 4
        versions = [json.loads(line)["rule_version"] for line in lines]
        assert versions == ["test-v1", "test-v1", "test-v2", "test-v2"]

    def test_creates_parent_directory_if_missing(self, tmp_path: Path) -> None:
        audit_log_path = tmp_path / "nested" / "audit.jsonl"
        append_audit_records(_flagged(), audit_log_path, rule_version="test-v1")
        assert audit_log_path.exists()

    def test_record_shape_matches_documented_fields_exactly(self, tmp_path: Path) -> None:
        audit_log_path = tmp_path / "audit.jsonl"
        append_audit_records(_flagged(), audit_log_path, rule_version="test-v1")

        record = json.loads(audit_log_path.read_text(encoding="utf-8").splitlines()[0])
        assert set(record) == DOCUMENTED_FIELDS
        assert record["input_reference"] == "T1"
        assert record["rule_id"] == "RULE-A"
        assert record["rule_version"] == "test-v1"
        assert record["reason"] == "reason A"
        assert record["reviewer_decision"] is None

    def test_respects_custom_id_column(self, tmp_path: Path) -> None:
        audit_log_path = tmp_path / "audit.jsonl"
        append_audit_records(
            _flagged(id_column="incident_id"),
            audit_log_path,
            rule_version="test-v1",
            id_column="incident_id",
        )
        record = json.loads(audit_log_path.read_text(encoding="utf-8").splitlines()[0])
        assert record["input_reference"] == "T1"

    def test_no_raw_pii_field_ever_leaks_into_a_record(self, tmp_path: Path) -> None:
        audit_log_path = tmp_path / "audit.jsonl"
        flagged = pd.DataFrame(
            {
                "transaction_id": ["T1"],
                "rule_id": ["RULE-A"],
                "reason": ["reason A"],
                # a raw PII column that a careless caller might leave on the frame -
                # must never appear in the written record regardless.
                "customer_name": ["Alice Sharma"],
            }
        )
        append_audit_records(flagged, audit_log_path, rule_version="test-v1")
        record = json.loads(audit_log_path.read_text(encoding="utf-8").splitlines()[0])
        assert set(record) == DOCUMENTED_FIELDS
        assert "Alice Sharma" not in json.dumps(record)
