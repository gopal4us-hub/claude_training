"""SQLAlchemy models for the canonical finance model and session/audit metadata.

Canonical fact fields follow CLAUDE.md section 3.1: entity, statement, account,
period, scenario, currency, unit, amount, source locator and lineage.
"""
from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class FileStatus(str, enum.Enum):
    QUEUED = "queued"
    SCANNING = "scanning"
    VALIDATING = "validating"
    EXTRACTING = "extracting"
    READY = "ready"
    WARNING = "warning"
    REJECTED = "rejected"


class UploadedFile(Base):
    """Immutable record of an original uploaded file. Never overwritten."""

    __tablename__ = "uploaded_files"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)  # content hash
    session_id: Mapped[str] = mapped_column(String(64), index=True)
    original_filename: Mapped[str] = mapped_column(String(512))
    sanitized_filename: Mapped[str] = mapped_column(String(512))
    storage_path: Mapped[str] = mapped_column(String(1024))
    content_hash: Mapped[str] = mapped_column(String(64), index=True)
    extension: Mapped[str] = mapped_column(String(16))
    mime_type: Mapped[str] = mapped_column(String(128))
    size_bytes: Mapped[int] = mapped_column()
    status: Mapped[FileStatus] = mapped_column(Enum(FileStatus), default=FileStatus.QUEUED)
    status_reasons: Mapped[list] = mapped_column(JSON, default=list)
    is_duplicate_of: Mapped[str | None] = mapped_column(String(64), nullable=True)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime)

    facts: Mapped[list["FinancialFact"]] = relationship(back_populates="source_file")


class FinancialFact(Base):
    """A single normalized financial data point in the canonical model."""

    __tablename__ = "financial_facts"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String(64), index=True)
    source_file_id: Mapped[str] = mapped_column(ForeignKey("uploaded_files.id"))

    entity: Mapped[str] = mapped_column(String(256))
    statement_type: Mapped[str] = mapped_column(String(64))  # income_statement, balance_sheet, cash_flow, budget, actual, forecast, schedule
    account: Mapped[str] = mapped_column(String(256))
    period: Mapped[str] = mapped_column(String(32))  # e.g. 2025-Q1, 2025-12
    scenario: Mapped[str] = mapped_column(String(64), default="actual")  # actual, budget, forecast
    currency: Mapped[str] = mapped_column(String(8))
    unit: Mapped[str] = mapped_column(String(16), default="1")  # 1, thousands, millions
    amount: Mapped[str] = mapped_column(Numeric(precision=24, scale=6))  # Decimal-backed

    sheet_or_page: Mapped[str] = mapped_column(String(128))
    cell_or_row: Mapped[str] = mapped_column(String(128))
    lineage: Mapped[str] = mapped_column(Text)  # human-readable derivation note

    source_file: Mapped[UploadedFile] = relationship(back_populates="facts")


class GovernanceProfile(Base):
    """Selected region/policy profile for a session. Analysis is blocked until set."""

    __tablename__ = "governance_profiles"

    session_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    profile_key: Mapped[str] = mapped_column(String(64))
    selected_at: Mapped[datetime] = mapped_column(DateTime)


class AnalysisRun(Base):
    __tablename__ = "analysis_runs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    session_id: Mapped[str] = mapped_column(String(64), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime)
    validation_status: Mapped[str] = mapped_column(String(16))  # passed, warning, blocked
    result_json: Mapped[dict] = mapped_column(JSON)


class AuditEntry(Base):
    __tablename__ = "audit_entries"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String(64), index=True)
    correlation_id: Mapped[str] = mapped_column(String(64))
    timestamp: Mapped[datetime] = mapped_column(DateTime)
    action: Mapped[str] = mapped_column(String(128))
    actor: Mapped[str] = mapped_column(String(128), default="system")
    detail: Mapped[dict] = mapped_column(JSON)
