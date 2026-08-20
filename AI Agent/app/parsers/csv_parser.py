from __future__ import annotations

import csv

from app.parsers.common import EXPECTED_HEADERS, ParseResult, RawRow, parse_amount


def parse_csv(path: str, filename: str) -> ParseResult:
    warnings: list[str] = []
    rows: list[RawRow] = []

    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames is None:
                return ParseResult(rows=[], errors=["CSV file has no header row"], extraction_quality="low")

            normalized_fields = {name: name.strip().lower() for name in reader.fieldnames}
            present = set(normalized_fields.values())
            missing_headers = [h for h in EXPECTED_HEADERS if h not in present]
            if missing_headers:
                return ParseResult(
                    rows=[],
                    errors=[
                        f"CSV does not match the expected long-format template "
                        f"(missing columns: {', '.join(missing_headers)})"
                    ],
                    extraction_quality="low",
                )

            for line_no, raw_row in enumerate(reader, start=2):
                row = {normalized_fields[k]: v for k, v in raw_row.items() if k in normalized_fields}
                if not row.get("entity"):
                    continue

                amount, amount_warning = parse_amount(row.get("amount"))
                row_warnings = [amount_warning] if amount_warning else []

                rows.append(
                    RawRow(
                        entity=row["entity"],
                        statement_type=row["statement"].strip().lower().replace(" ", "_"),
                        account_label=row["account"],
                        period=row["period"],
                        scenario=row["scenario"].strip().lower(),
                        currency=row["currency"].strip().upper(),
                        unit=(row.get("unit") or "1").strip().lower(),
                        amount=amount,
                        sheet_or_page=filename,
                        cell_or_row=f"row {line_no}",
                        warnings=row_warnings,
                    )
                )
    except UnicodeDecodeError as exc:
        return ParseResult(rows=[], errors=[f"unsupported encoding: {exc}"], extraction_quality="low")

    quality = "medium" if warnings else "high"
    return ParseResult(rows=rows, warnings=warnings, extraction_quality=quality)
