"""In-memory canonical fact representation and lookup helpers used across the
finance engine, before/after persistence to the database."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Fact:
    entity: str
    statement_type: str
    account: str  # canonical key if recognized, else raw label
    canonical_account: str | None
    period: str
    scenario: str
    currency: str
    unit: str
    amount: Decimal
    source_file_id: str
    source_filename: str
    sheet_or_page: str
    cell_or_row: str

    def source_locator(self) -> str:
        return f"{self.source_filename} / {self.sheet_or_page} / {self.cell_or_row}"


def find(
    facts: list[Fact],
    *,
    canonical_account: str,
    period: str,
    scenario: str = "actual",
    entity: str | None = None,
) -> Fact | None:
    for fact in facts:
        if (
            fact.canonical_account == canonical_account
            and fact.period == period
            and fact.scenario == scenario
            and (entity is None or fact.entity == entity)
        ):
            return fact
    return None


def periods_present(facts: list[Fact]) -> list[str]:
    return sorted({f.period for f in facts})
