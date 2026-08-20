from decimal import Decimal

from app.finance import canonical_model as cm
from app.finance.reconciliation import check_balance_sheet, check_cash_flow_tie_out, check_gross_profit


def _fact(canonical_account, period, amount):
    return cm.Fact(
        entity="Acme",
        statement_type="balance_sheet",
        account=canonical_account,
        canonical_account=canonical_account,
        period=period,
        scenario="actual",
        currency="USD",
        unit="1",
        amount=Decimal(amount),
        source_file_id="f1",
        source_filename="test.xlsx",
        sheet_or_page="Sheet1",
        cell_or_row="B2",
    )


def test_balance_sheet_passes_when_balanced():
    facts = [_fact("total_assets", "2025-Q1", "2000"), _fact("total_liabilities", "2025-Q1", "1000"), _fact("equity", "2025-Q1", "1000")]
    check = check_balance_sheet(facts, "2025-Q1")
    assert check.status == "passed"
    assert check.difference == "0"


def test_balance_sheet_blocked_when_unbalanced():
    facts = [_fact("total_assets", "2025-Q1", "2000"), _fact("total_liabilities", "2025-Q1", "1000"), _fact("equity", "2025-Q1", "500")]
    check = check_balance_sheet(facts, "2025-Q1")
    assert check.status == "blocked"


def test_balance_sheet_not_applicable_when_missing_rows():
    facts = [_fact("total_assets", "2025-Q1", "2000")]
    check = check_balance_sheet(facts, "2025-Q1")
    assert check.status == "not_applicable"
    assert "total_liabilities" in check.detail


def test_gross_profit_identity_warning_on_mismatch():
    facts = [_fact("revenue", "2025-Q1", "1000"), _fact("cost_of_sales", "2025-Q1", "600"), _fact("gross_profit", "2025-Q1", "350")]
    check = check_gross_profit(facts, "2025-Q1")
    assert check.status == "warning"


def test_cash_flow_tie_out_passes():
    facts = [_fact("cash_beginning", "2025-Q1", "300"), _fact("operating_cash_flow", "2025-Q1", "40"), _fact("cash_ending", "2025-Q1", "340")]
    check = check_cash_flow_tie_out(facts, "2025-Q1")
    assert check.status == "passed"
