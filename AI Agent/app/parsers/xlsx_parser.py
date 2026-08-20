from __future__ import annotations

import openpyxl

from app.parsers.common import EXPECTED_HEADERS, ParseResult, RawRow, parse_amount


def parse_xlsx(path: str, filename: str) -> ParseResult:
    warnings: list[str] = []
    errors: list[str] = []
    rows: list[RawRow] = []

    try:
        wb_values = openpyxl.load_workbook(path, data_only=True)
        wb_formulas = openpyxl.load_workbook(path, data_only=False)
    except Exception as exc:  # noqa: BLE001 - surfaced as a hard extraction error
        return ParseResult(rows=[], errors=[f"could not open workbook: {exc}"], extraction_quality="low")

    for sheet_name in wb_values.sheetnames:
        ws_values = wb_values[sheet_name]
        ws_formulas = wb_formulas[sheet_name]

        if ws_values.sheet_state != "visible":
            warnings.append(f"sheet '{sheet_name}' is hidden and was still parsed; verify it should be included")

        header_row = None
        header_map: dict[str, int] = {}
        for row in ws_values.iter_rows(min_row=1, max_row=1):
            for cell in row:
                if cell.value is None:
                    continue
                key = str(cell.value).strip().lower()
                if key in EXPECTED_HEADERS:
                    header_map[key] = cell.column
            header_row = row[0].row if row else None

        missing_headers = [h for h in EXPECTED_HEADERS if h not in header_map]
        if missing_headers:
            warnings.append(
                f"sheet '{sheet_name}' does not match the expected long-format template "
                f"(missing columns: {', '.join(missing_headers)}); skipped"
            )
            continue

        for row_idx in range(2, ws_values.max_row + 1):
            entity_cell = ws_values.cell(row=row_idx, column=header_map["entity"])
            if entity_cell.value in (None, ""):
                continue  # blank row, not an error

            def cell_value(col_key: str):
                return ws_values.cell(row=row_idx, column=header_map[col_key]).value

            amount_cell = ws_values.cell(row=row_idx, column=header_map["amount"])
            amount_formula_cell = ws_formulas.cell(row=row_idx, column=header_map["amount"])
            row_warnings: list[str] = []

            if isinstance(amount_formula_cell.value, str) and amount_formula_cell.value.startswith("="):
                if amount_cell.value is None:
                    row_warnings.append("formula cell has no cached value; verify workbook was saved with calculation on")

            amount, amount_warning = parse_amount(amount_cell.value)
            if amount_warning:
                row_warnings.append(amount_warning)

            locator = f"{sheet_name}!{amount_cell.coordinate}"
            rows.append(
                RawRow(
                    entity=str(cell_value("entity")),
                    statement_type=str(cell_value("statement")).strip().lower().replace(" ", "_"),
                    account_label=str(cell_value("account")),
                    period=str(cell_value("period")),
                    scenario=str(cell_value("scenario")).strip().lower(),
                    currency=str(cell_value("currency")).strip().upper(),
                    unit=str(cell_value("unit")).strip().lower() if cell_value("unit") else "1",
                    amount=amount,
                    sheet_or_page=sheet_name,
                    cell_or_row=locator,
                    warnings=row_warnings,
                )
            )

    quality = "high"
    if errors:
        quality = "low"
    elif warnings:
        quality = "medium"

    return ParseResult(rows=rows, warnings=warnings, errors=errors, extraction_quality=quality)
