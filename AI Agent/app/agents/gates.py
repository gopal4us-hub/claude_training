"""Validation gates (CLAUDE.md section 5). Each gate returns passed/warning/blocked
with reasons. A blocked gate halts only the affected calculation."""
from __future__ import annotations

from dataclasses import dataclass, field

from app.parsers.common import ParseResult
from app.security import file_validation, malware_scan


@dataclass
class GateResult:
    gate: str
    status: str  # passed, warning, blocked
    reasons: list[str] = field(default_factory=list)


def upload_gate(
    filename: str,
    extension: str,
    content: bytes,
    session_file_count: int,
    session_bytes_used: int,
) -> GateResult:
    validation = file_validation.validate_upload(filename, extension, content, session_file_count, session_bytes_used)
    if validation.status == "blocked":
        return GateResult(gate="upload", status="blocked", reasons=validation.reasons)

    scan_result = malware_scan.scan(content, extension)
    if not scan_result.clean:
        return GateResult(gate="upload", status="blocked", reasons=scan_result.reasons)

    return GateResult(gate="upload", status="passed", reasons=[])


def extraction_gate(parse_result: ParseResult) -> GateResult:
    if parse_result.errors:
        return GateResult(gate="extraction", status="blocked", reasons=parse_result.errors)
    if not parse_result.rows:
        return GateResult(
            gate="extraction",
            status="blocked",
            reasons=["no recognizable data rows were extracted from this file"],
        )
    row_warnings = [w for row in parse_result.rows for w in row.warnings]
    all_warnings = parse_result.warnings + row_warnings
    if all_warnings or parse_result.extraction_quality != "high":
        return GateResult(gate="extraction", status="warning", reasons=all_warnings or [f"extraction quality: {parse_result.extraction_quality}"])
    return GateResult(gate="extraction", status="passed", reasons=[])


def integrity_gate(reconciliation_checks: list) -> GateResult:
    blocked = [c for c in reconciliation_checks if c.status == "blocked"]
    warnings = [c for c in reconciliation_checks if c.status == "warning"]
    if blocked:
        return GateResult(gate="financial_integrity", status="blocked", reasons=[f"{c.name}: {c.detail}" for c in blocked])
    if warnings:
        return GateResult(gate="financial_integrity", status="warning", reasons=[f"{c.name}: {c.detail}" for c in warnings])
    return GateResult(gate="financial_integrity", status="passed", reasons=[])


def preanswer_gate(claim_evidence_map: list[dict]) -> GateResult:
    """Every claim must carry either source locators or a formula+inputs
    record. If any material claim lacks evidence, the caller must remove it."""
    unsupported = [c for c in claim_evidence_map if not c.get("sources") and not c.get("formula")]
    if unsupported:
        return GateResult(
            gate="pre_answer",
            status="blocked",
            reasons=[f"claim '{c.get('claim', '?')}' has no supporting evidence" for c in unsupported],
        )
    return GateResult(gate="pre_answer", status="passed", reasons=[])


def export_gate(human_reviewed: bool) -> GateResult:
    if not human_reviewed:
        return GateResult(
            gate="export",
            status="blocked",
            reasons=["human review acknowledgement is required before export (CLAUDE.md section 2.5 / 5.5)"],
        )
    return GateResult(gate="export", status="passed", reasons=[])
