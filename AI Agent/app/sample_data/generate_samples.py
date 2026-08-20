"""Generates synthetic sample files for testing (CLAUDE.md section 19).

These files contain entirely fabricated numbers for a fictitious entity,
"Synthetic Demo Co". They must never be treated as real financial data.
Run: python -m app.sample_data.generate_samples
"""
from __future__ import annotations

from pathlib import Path

import openpyxl
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle

OUT_DIR = Path(__file__).resolve().parent
ENTITY = "Synthetic Demo Co (SYNTHETIC DEMO DATA)"
CURRENCY = "USD"
UNIT = "1"

HEADERS = ["Entity", "Statement", "Account", "Period", "Scenario", "Currency", "Unit", "Amount"]

INCOME_STATEMENT_ACTUAL = {
    "2024-Q1": dict(revenue=1000000, cost_of_sales=600000, gross_profit=400000, operating_expenses=150000,
                    depreciation_and_amortization=50000, ebitda=250000, ebit=200000, interest_expense=20000,
                    income_tax_expense=45000, net_income=135000),
    "2024-Q2": dict(revenue=1100000, cost_of_sales=650000, gross_profit=450000, operating_expenses=160000,
                    depreciation_and_amortization=50000, ebitda=290000, ebit=240000, interest_expense=20000,
                    income_tax_expense=55000, net_income=165000),
    "2024-Q3": dict(revenue=1200000, cost_of_sales=700000, gross_profit=500000, operating_expenses=170000,
                    depreciation_and_amortization=50000, ebitda=330000, ebit=280000, interest_expense=19000,
                    income_tax_expense=65000, net_income=196000),
    "2024-Q4": dict(revenue=1300000, cost_of_sales=760000, gross_profit=540000, operating_expenses=180000,
                    depreciation_and_amortization=50000, ebitda=360000, ebit=310000, interest_expense=19000,
                    income_tax_expense=72000, net_income=219000),
    "2025-Q1": dict(revenue=1250000, cost_of_sales=730000, gross_profit=520000, operating_expenses=185000,
                    depreciation_and_amortization=50000, ebitda=335000, ebit=285000, interest_expense=18000,
                    income_tax_expense=63000, net_income=204000),
}

INCOME_STATEMENT_BUDGET = {
    "2024-Q1": dict(revenue=950000, cost_of_sales=580000, operating_expenses=140000, net_income=120000),
    "2024-Q2": dict(revenue=1050000, cost_of_sales=630000, operating_expenses=150000, net_income=150000),
    "2024-Q3": dict(revenue=1150000, cost_of_sales=680000, operating_expenses=160000, net_income=180000),
    "2024-Q4": dict(revenue=1250000, cost_of_sales=730000, operating_expenses=170000, net_income=200000),
    "2025-Q1": dict(revenue=1300000, cost_of_sales=760000, operating_expenses=180000, net_income=220000),
}

ACCOUNT_LABELS = {
    "revenue": "Total Revenue",
    "cost_of_sales": "Cost of Sales",
    "gross_profit": "Gross Profit",
    "operating_expenses": "Operating Expenses",
    "depreciation_and_amortization": "Depreciation and Amortization",
    "ebitda": "EBITDA",
    "ebit": "EBIT",
    "interest_expense": "Interest Expense",
    "income_tax_expense": "Income Tax Expense",
    "net_income": "Net Income",
    "cash": "Cash and Cash Equivalents",
    "marketable_securities": "Marketable Securities",
    "receivables": "Accounts Receivable",
    "current_assets": "Total Current Assets",
    "total_assets": "Total Assets",
    "current_liabilities": "Total Current Liabilities",
    "total_liabilities": "Total Liabilities",
    "interest_bearing_debt": "Total Debt",
    "equity": "Total Stockholders Equity",
    "cash_beginning": "Cash, Beginning of Period",
    "cash_ending": "Cash, End of Period",
    "operating_cash_flow": "Net Cash from Operating Activities",
}

BALANCE_SHEET_ACTUAL = {
    "2024-Q4": dict(cash=300000, marketable_securities=50000, receivables=200000, current_assets=700000,
                    total_assets=2000000, current_liabilities=400000, total_liabilities=1000000,
                    interest_bearing_debt=700000, equity=1000000),
    "2025-Q1": dict(cash=340000, marketable_securities=55000, receivables=210000, current_assets=730000,
                    total_assets=2080000, current_liabilities=410000, total_liabilities=1020000,
                    interest_bearing_debt=690000, equity=1060000),
}

CASH_FLOW_ACTUAL = {
    "2024-Q4": dict(cash_beginning=250000, operating_cash_flow=50000, cash_ending=300000),
    "2025-Q1": dict(cash_beginning=300000, operating_cash_flow=40000, cash_ending=340000),
}


def _rows_for_statement(statement: str, scenario: str, data_by_period: dict) -> list[list]:
    rows = []
    for period, accounts in data_by_period.items():
        for key, amount in accounts.items():
            rows.append([ENTITY, statement, ACCOUNT_LABELS[key], period, scenario, CURRENCY, UNIT, amount])
    return rows


def build_xlsx(path: Path) -> None:
    wb = openpyxl.Workbook()

    ws_income = wb.active
    ws_income.title = "Income Statement"
    ws_income.append(HEADERS)
    for row in _rows_for_statement("income_statement", "actual", INCOME_STATEMENT_ACTUAL):
        ws_income.append(row)
    for row in _rows_for_statement("income_statement", "budget", INCOME_STATEMENT_BUDGET):
        ws_income.append(row)

    ws_balance = wb.create_sheet("Balance Sheet")
    ws_balance.append(HEADERS)
    for row in _rows_for_statement("balance_sheet", "actual", BALANCE_SHEET_ACTUAL):
        ws_balance.append(row)

    ws_cash = wb.create_sheet("Cash Flow")
    ws_cash.append(HEADERS)
    for row in _rows_for_statement("cash_flow", "actual", CASH_FLOW_ACTUAL):
        ws_cash.append(row)

    wb.save(path)


def build_pdf(path: Path) -> None:
    doc = SimpleDocTemplate(str(path), pagesize=letter)
    table_data = [HEADERS]
    for row in _rows_for_statement("income_statement", "actual", {"2025-Q1": INCOME_STATEMENT_ACTUAL["2025-Q1"]}):
        table_data.append([str(c) for c in row])

    table = Table(table_data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e6f0f5")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("FONTSIZE", (0, 0), (-1, -1), 7),
            ]
        )
    )
    doc.build([table])


def main() -> None:
    build_xlsx(OUT_DIR / "sample_financial_statements.xlsx")
    build_pdf(OUT_DIR / "sample_financial_statements.pdf")
    print(f"Wrote sample files to {OUT_DIR}")


if __name__ == "__main__":
    main()
