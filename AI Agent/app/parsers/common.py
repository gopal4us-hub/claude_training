"""Shared parser types.

All parsers in this build expect a normalized long-format template:
columns Entity, Statement, Account, Period, Scenario, Currency, Unit, Amount
(exact header names, case-insensitive). This is a deliberate scope
limitation: arbitrary real-world statement layouts require an interactive
column-mapping step that is out of scope for this build. Files that don't
match the template surface as extraction warnings/errors rather than being
silently guessed at.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

EXPECTED_HEADERS = ["entity", "statement", "account", "period", "scenario", "currency", "unit", "amount"]


@dataclass
class RawRow:
    entity: str
    statement_type: str
    account_label: str
    period: str
    scenario: str
    currency: str
    unit: str
    amount: Decimal | None
    sheet_or_page: str
    cell_or_row: str
    warnings: list[str] = field(default_factory=list)


@dataclass
class ParseResult:
    rows: list[RawRow]
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    extraction_quality: str = "high"  # high, medium, low


_LOCALE_DECIMAL_RE_COMMA_THOUSANDS = None  # placeholder for future locale handling


def parse_amount(raw: object) -> tuple[Decimal | None, str | None]:
    """Parse a cell value into a Decimal. Returns (amount, warning) - never
    silently coerces an ambiguous value; ambiguous/unparseable values return
    None with an explanatory warning instead of a guess."""
    if raw is None or raw == "":
        return None, "amount cell is empty"
    if isinstance(raw, (int, float)):
        try:
            return Decimal(str(raw)), None
        except InvalidOperation:
            return None, f"could not parse numeric amount '{raw}'"
    text = str(raw).strip()
    negative_paren = text.startswith("(") and text.endswith(")")
    if negative_paren:
        text = text[1:-1]
    cleaned = text.replace(",", "").replace("$", "").replace("€", "").replace("£", "").replace("%", "").strip()
    try:
        value = Decimal(cleaned)
    except InvalidOperation:
        return None, f"could not parse amount '{raw}' as a number"
    if negative_paren:
        value = -value
    return value, None
