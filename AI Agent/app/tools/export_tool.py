"""Export/deployment tool: builds report artifacts after the export gate passes
(CLAUDE.md section 3.2 / 5.5)."""
from __future__ import annotations

from pathlib import Path

import openpyxl
from openpyxl.utils import get_column_letter

from app.security.formula_injection import escape_cell


def export_kpi_report_xlsx(kpis: list[dict], reconciliation: list[dict], output_path: str, synthetic: bool) -> str:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "KPI Report"

    if synthetic:
        ws.append(["SYNTHETIC DEMO DATA - NOT A REAL COMPANY - DO NOT USE FOR DECISIONS"])

    ws.append(["KPI", "Period", "Value", "Currency", "Unit", "Status", "Formula", "Sources"])
    for kpi in kpis:
        sources = "; ".join(i["source"] for i in kpi.get("inputs", []))
        ws.append(
            [
                escape_cell(kpi["label"]),
                escape_cell(kpi["period"]),
                escape_cell(kpi["value"] or "not computable"),
                escape_cell(kpi["currency"] or ""),
                escape_cell(kpi["unit"] or ""),
                escape_cell(kpi["status"]),
                escape_cell(kpi["formula"]),
                escape_cell(sources),
            ]
        )

    ws2 = wb.create_sheet("Reconciliation")
    ws2.append(["Check", "Status", "Detail", "Difference"])
    for check in reconciliation:
        ws2.append([escape_cell(check["name"]), escape_cell(check["status"]), escape_cell(check["detail"]), escape_cell(check["difference"] or "")])

    for sheet in (ws, ws2):
        for col_idx in range(1, sheet.max_column + 1):
            sheet.column_dimensions[get_column_letter(col_idx)].width = 28

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    return output_path
