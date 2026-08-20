from decimal import Decimal

from app.finance import canonical_model as cm
from app.finance.kpi import compute_kpi


def _fact(canonical_account, period, amount, scenario="actual", entity="Acme"):
    return cm.Fact(
        entity=entity,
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


def test_gross_margin_computed():
    facts = [_fact("gross_profit", "2025-Q1", "400"), _fact("revenue", "2025-Q1", "1000")]
    result = compute_kpi("gross_margin", facts, "2025-Q1", None)
    assert result.status == "computed"
    assert result.value == "0.4000"
    assert len(result.inputs) == 2


def test_gross_margin_missing_input_abstains():
    facts = [_fact("revenue", "2025-Q1", "1000")]
    result = compute_kpi("gross_margin", facts, "2025-Q1", None)
    assert result.status == "not_computable"
    assert "gross_profit" in result.missing[0]


def test_current_ratio_division_by_zero():
    facts = [_fact("current_assets", "2025-Q1", "500"), _fact("current_liabilities", "2025-Q1", "0")]
    result = compute_kpi("current_ratio", facts, "2025-Q1", None)
    assert result.status == "not_computable"
    assert "division by zero" in result.missing[0]


def test_revenue_growth_uses_prior_period():
    facts = [_fact("revenue", "2025-Q1", "1100"), _fact("revenue", "2024-Q4", "1000")]
    result = compute_kpi("revenue_growth", facts, "2025-Q1", "2024-Q4")
    assert result.status == "computed"
    assert result.value == "0.1000"


def test_revenue_growth_negative_value():
    facts = [_fact("revenue", "2025-Q1", "900"), _fact("revenue", "2024-Q4", "1000")]
    result = compute_kpi("revenue_growth", facts, "2025-Q1", "2024-Q4")
    assert result.value == "-0.1000"


def test_roa_uses_average_of_two_periods():
    facts = [
        _fact("net_income", "2025-Q1", "100"),
        _fact("total_assets", "2025-Q1", "2000"),
        _fact("total_assets", "2024-Q4", "1000"),
    ]
    result = compute_kpi("roa", facts, "2025-Q1", "2024-Q4")
    assert result.status == "computed"
    # average total assets = 1500, net income 100 => 0.0667
    assert result.value == "0.0667"
