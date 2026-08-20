"""Variance analysis: actual vs budget/forecast/prior period/approved baseline
(CLAUDE.md section 6.2)."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from app.finance import canonical_model as cm

DECIMAL_PLACES = Decimal("0.0001")

# Accounts where a higher actual is conventionally favorable (revenue-like) vs
# unfavorable (expense-like). Anything not listed here is reported with
# neutral language because the direction of "good" is not known without
# explicit account-behavior evidence.
_FAVORABLE_WHEN_HIGHER = {"revenue", "gross_profit", "ebitda", "ebit", "net_income", "operating_cash_flow"}
_FAVORABLE_WHEN_LOWER = {"cost_of_sales", "operating_expenses", "interest_expense", "tax_expense"}


@dataclass
class VarianceResult:
    account: str
    period: str
    actual_scenario: str
    baseline_scenario: str
    actual_value: str | None
    baseline_value: str | None
    absolute_variance: str | None
    percentage_variance: str | None
    direction_label: str  # favorable, unfavorable, neutral, not_computable
    status: str
    missing: list[str]
    actual_source: str | None
    baseline_source: str | None


def compute_variance(
    facts: list[cm.Fact],
    canonical_account: str,
    period: str,
    actual_scenario: str = "actual",
    baseline_scenario: str = "budget",
    entity: str | None = None,
) -> VarianceResult:
    actual_fact = cm.find(facts, canonical_account=canonical_account, period=period, scenario=actual_scenario, entity=entity)
    baseline_fact = cm.find(facts, canonical_account=canonical_account, period=period, scenario=baseline_scenario, entity=entity)

    missing = []
    if actual_fact is None:
        missing.append(f"{canonical_account} for {period}/{actual_scenario}")
    if baseline_fact is None:
        missing.append(f"{canonical_account} for {period}/{baseline_scenario}")

    if missing:
        return VarianceResult(
            account=canonical_account,
            period=period,
            actual_scenario=actual_scenario,
            baseline_scenario=baseline_scenario,
            actual_value=None,
            baseline_value=None,
            absolute_variance=None,
            percentage_variance=None,
            direction_label="not_computable",
            status="blocked",
            missing=missing,
            actual_source=None,
            baseline_source=None,
        )

    absolute = actual_fact.amount - baseline_fact.amount
    percentage = None if baseline_fact.amount == 0 else (absolute / abs(baseline_fact.amount)).quantize(DECIMAL_PLACES, rounding=ROUND_HALF_UP)

    if canonical_account in _FAVORABLE_WHEN_HIGHER:
        direction = "favorable" if absolute > 0 else ("unfavorable" if absolute < 0 else "neutral")
    elif canonical_account in _FAVORABLE_WHEN_LOWER:
        direction = "favorable" if absolute < 0 else ("unfavorable" if absolute > 0 else "neutral")
    else:
        direction = "neutral"  # account behavior unknown - do not label favorable/unfavorable

    return VarianceResult(
        account=canonical_account,
        period=period,
        actual_scenario=actual_scenario,
        baseline_scenario=baseline_scenario,
        actual_value=str(actual_fact.amount),
        baseline_value=str(baseline_fact.amount),
        absolute_variance=str(absolute),
        percentage_variance=str(percentage) if percentage is not None else None,
        direction_label=direction,
        status="passed" if percentage is not None else "warning",
        missing=[] if percentage is not None else [f"{canonical_account} baseline is zero; percentage variance not computable"],
        actual_source=actual_fact.source_locator(),
        baseline_source=baseline_fact.source_locator(),
    )
