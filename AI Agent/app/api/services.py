from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from app.agents.gates import extraction_gate
from app.db.models import FileStatus, FinancialFact, UploadedFile
from app.finance import canonical_model as cm
from app.finance.canonical_accounts import canonicalize
from app.parsers.csv_parser import parse_csv
from app.parsers.pdf_parser import parse_pdf
from app.parsers.xlsx_parser import parse_xlsx

PARSERS = {
    "xlsx": parse_xlsx,
    "xls": parse_xlsx,
    "csv": parse_csv,
    "pdf": parse_pdf,
}


def extract_and_persist(db: Session, uploaded: UploadedFile) -> None:
    """Runs the extraction gate + normalization for one uploaded file and
    persists resulting facts, or marks the file rejected/warning."""
    parser = PARSERS.get(uploaded.extension)
    if parser is None:
        uploaded.status = FileStatus.REJECTED
        uploaded.status_reasons = [f"no parser available for extension '.{uploaded.extension}'"]
        db.commit()
        return

    parse_result = parser(uploaded.storage_path, uploaded.original_filename)
    gate = extraction_gate(parse_result)

    if gate.status == "blocked":
        uploaded.status = FileStatus.REJECTED
        uploaded.status_reasons = gate.reasons
        db.commit()
        return

    persisted = 0
    for row in parse_result.rows:
        if row.amount is None:
            continue
        fact = FinancialFact(
            session_id=uploaded.session_id,
            source_file_id=uploaded.id,
            entity=row.entity,
            statement_type=row.statement_type,
            account=row.account_label,
            period=row.period,
            scenario=row.scenario,
            currency=row.currency,
            unit=row.unit or "1",
            amount=row.amount,
            sheet_or_page=row.sheet_or_page,
            cell_or_row=row.cell_or_row,
            lineage=f"parsed from {uploaded.original_filename} by {parser.__module__}",
        )
        db.add(fact)
        persisted += 1

    uploaded.status = FileStatus.WARNING if gate.status == "warning" else FileStatus.READY
    uploaded.status_reasons = gate.reasons + ([] if persisted else ["no rows with a parseable amount were found"])
    db.commit()


def load_facts(db: Session, session_id: str) -> list[cm.Fact]:
    rows = (
        db.query(FinancialFact, UploadedFile)
        .join(UploadedFile, FinancialFact.source_file_id == UploadedFile.id)
        .filter(FinancialFact.session_id == session_id)
        .all()
    )
    facts = []
    for fact_row, file_row in rows:
        facts.append(
            cm.Fact(
                entity=fact_row.entity,
                statement_type=fact_row.statement_type,
                account=fact_row.account,
                canonical_account=canonicalize(fact_row.account),
                period=fact_row.period,
                scenario=fact_row.scenario,
                currency=fact_row.currency,
                unit=fact_row.unit,
                amount=Decimal(str(fact_row.amount)),
                source_file_id=fact_row.source_file_id,
                source_filename=file_row.original_filename,
                sheet_or_page=fact_row.sheet_or_page,
                cell_or_row=fact_row.cell_or_row,
            )
        )
    return facts


def file_evidence_summary(db: Session, uploaded: UploadedFile) -> dict:
    facts = (
        db.query(FinancialFact)
        .filter(FinancialFact.source_file_id == uploaded.id)
        .all()
    )
    return {
        "statement_types": sorted({f.statement_type for f in facts}),
        "periods": sorted({f.period for f in facts}),
        "entities": sorted({f.entity for f in facts}),
        "currencies": sorted({f.currency for f in facts}),
    }


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()
