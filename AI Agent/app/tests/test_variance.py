from decimal import Decimal

from app.finance import canonical_model as cm
from app.finance.variance import compute_variance


def _fact(canonical_account, period, amount, scenario):
    return cm.Fact(
        entity="Acme",
        statement_type="income_statement",
        account=canonical_account,
        canonical_account=canonical_account,
        period=period,
        scenario=scenario,
        currency="USD",
        unit="1",
        amount=Decimal(amount),
        source_file_id="f1",
        source_filename="test.xlsx",
        sheet_or_page="Sheet1",
        cell_or_row="B2",
    )


def test_revenue_variance_favorable_when_actual_higher():
    facts = [_fact("revenue", "2025-Q1", "1100", "actual"), _fact("revenue", "2025-Q1", "1000", "budget")]
    result = compute_variance(facts, "revenue", "2025-Q1")
    assert result.absolute_variance == "100"
    assert result.direction_label == "favorable"


def test_expense_variance_unfavorable_when_actual_higher():
    facts = [_fact("operating_expenses", "2025-Q1", "200", "actual"), _fact("operating_expenses", "2025-Q1", "150", "budget")]
    result = compute_variance(facts, "operating_expenses", "2025-Q1")
    assert result.direction_label == "unfavorable"


def test_unknown_account_behavior_is_neutral():
    facts = [_fact("cash", "2025-Q1", "200", "actual"), _fact("cash", "2025-Q1", "150", "budget")]
    result = compute_variance(facts, "cash", "2025-Q1")
    assert result.direction_label == "neutral"


def test_missing_baseline_blocks():
    facts = [_fact("revenue", "2025-Q1", "1100", "actual")]
    result = compute_variance(facts, "revenue", "2025-Q1")
    assert result.status == "blocked"
    assert result.direction_label == "not_computable"
