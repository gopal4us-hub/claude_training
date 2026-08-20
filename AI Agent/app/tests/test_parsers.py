from decimal import Decimal
from pathlib import Path

from app.parsers.csv_parser import parse_csv
from app.parsers.xlsx_parser import parse_xlsx

SAMPLE_XLSX = Path(__file__).resolve().parent.parent / "sample_data" / "sample_financial_statements.xlsx"


def test_xlsx_golden_file_extracts_known_cell():
    result = parse_xlsx(str(SAMPLE_XLSX), "sample_financial_statements.xlsx")
    assert not result.errors

    revenue_row = next(
        r for r in result.rows if r.account_label == "Total Revenue" and r.period == "2024-Q1" and r.scenario == "actual"
    )
    assert revenue_row.amount == Decimal("1000000")
    assert revenue_row.cell_or_row == "Income Statement!H2"
    assert revenue_row.statement_type == "income_statement"


def test_xlsx_extracts_all_three_sheets():
    result = parse_xlsx(str(SAMPLE_XLSX), "sample_financial_statements.xlsx")
    sheets = {r.sheet_or_page for r in result.rows}
    assert sheets == {"Income Statement", "Balance Sheet", "Cash Flow"}


def test_xlsx_missing_template_columns_is_skipped_not_guessed(tmp_path):
    import openpyxl

    path = tmp_path / "bad.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Account", "Value"])  # wrong headers entirely
    ws.append(["Revenue", 1000])
    wb.save(path)

    result = parse_xlsx(str(path), "bad.xlsx")
    assert result.rows == []
    assert any("does not match the expected long-format template" in w for w in result.warnings)


def test_csv_parses_long_format(tmp_path):
    csv_path = tmp_path / "data.csv"
    csv_path.write_text(
        "Entity,Statement,Account,Period,Scenario,Currency,Unit,Amount\n"
        "Acme,income_statement,Total Revenue,2025-Q1,actual,USD,1,500000\n"
    )
    result = parse_csv(str(csv_path), "data.csv")
    assert len(result.rows) == 1
    assert result.rows[0].amount == Decimal("500000")
    assert result.rows[0].cell_or_row == "row 2"


def test_csv_ambiguous_amount_flagged_not_guessed(tmp_path):
    csv_path = tmp_path / "data.csv"
    csv_path.write_text(
        "Entity,Statement,Account,Period,Scenario,Currency,Unit,Amount\n"
        "Acme,income_statement,Total Revenue,2025-Q1,actual,USD,1,not-a-number\n"
    )
    result = parse_csv(str(csv_path), "data.csv")
    assert result.rows[0].amount is None
    assert result.rows[0].warnings
