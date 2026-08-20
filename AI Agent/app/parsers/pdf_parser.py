"""PDF table extraction via pdfplumber.

LIMITATION: this build extracts text-layer tables only - there is no OCR
step. A scanned/image-only PDF will produce zero rows and the file is
flagged with extraction_quality='low' so downstream processing abstains
rather than guessing values from an unreadable source.
"""
from __future__ import annotations

from app.parsers.common import EXPECTED_HEADERS, ParseResult, RawRow, parse_amount


def parse_pdf(path: str, filename: str) -> ParseResult:
    try:
        import pdfplumber
    except ImportError:
        return ParseResult(rows=[], errors=["pdfplumber is not installed"], extraction_quality="low")

    rows: list[RawRow] = []
    warnings: list[str] = []

    try:
        with pdfplumber.open(path) as pdf:
            if len(pdf.pages) == 0:
                return ParseResult(rows=[], errors=["PDF has no pages"], extraction_quality="low")

            any_table_found = False
            for page_no, page in enumerate(pdf.pages, start=1):
                tables = page.extract_tables()
                for table_no, table in enumerate(tables, start=1):
                    if not table or len(table) < 2:
                        continue
                    header = [str(c or "").strip().lower() for c in table[0]]
                    header_map = {h: i for i, h in enumerate(header) if h in EXPECTED_HEADERS}
                    missing = [h for h in EXPECTED_HEADERS if h not in header_map]
                    if missing:
                        continue  # not one of our normalized tables; skip silently, don't guess
                    any_table_found = True
                    for row_no, data_row in enumerate(table[1:], start=2):
                        if not data_row or not data_row[header_map["entity"]]:
                            continue
                        amount_raw = data_row[header_map["amount"]]
                        amount, amount_warning = parse_amount(amount_raw)
                        row_warnings = [amount_warning] if amount_warning else []
                        rows.append(
                            RawRow(
                                entity=str(data_row[header_map["entity"]]),
                                statement_type=str(data_row[header_map["statement"]]).strip().lower().replace(" ", "_"),
                                account_label=str(data_row[header_map["account"]]),
                                period=str(data_row[header_map["period"]]),
                                scenario=str(data_row[header_map["scenario"]]).strip().lower(),
                                currency=str(data_row[header_map["currency"]]).strip().upper(),
                                unit=str(data_row[header_map["unit"]] or "1").strip().lower(),
                                amount=amount,
                                sheet_or_page=f"page {page_no}, table {table_no}",
                                cell_or_row=f"row {row_no}",
                                warnings=row_warnings,
                            )
                        )
            if not any_table_found:
                warnings.append(
                    "no table matching the expected long-format template was found; "
                    "if this PDF is a scanned image, OCR is not implemented in this build"
                )
    except Exception as exc:  # noqa: BLE001
        return ParseResult(rows=[], errors=[f"could not read PDF: {exc}"], extraction_quality="low")

    quality = "low" if not rows else ("medium" if warnings else "high")
    return ParseResult(rows=rows, warnings=warnings, extraction_quality=quality)
