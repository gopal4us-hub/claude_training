"""Financial integrity gate checks (CLAUDE.md section 5.3)."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from app.finance import canonical_model as cm

DEFAULT_MATERIALITY_THRESHOLD = Decimal("0.01")  # 1% of the larger side, configurable


@dataclass
class ReconciliationCheck:
    name: str
    status: str  # passed, warning, blocked, not_applicable
    detail: str
    difference: str | None = None
    sources: list[str] | None = None


def check_balance_sheet(facts: list[cm.Fact], period: str, entity: str | None = None, materiality: Decimal = DEFAULT_MATERIALITY_THRESHOLD) -> ReconciliationCheck:
    assets = cm.find(facts, canonical_account="total_assets", period=period, entity=entity)
    liabilities = cm.find(facts, canonical_account="total_liabilities", period=period, entity=entity)
    equity = cm.find(facts, canonical_account="equity", period=period, entity=entity)

    if not (assets and liabilities and equity):
        missing = [n for n, f in [("total_assets", assets), ("total_liabilities", liabilities), ("equity", equity)] if f is None]
        return ReconciliationCheck(
            name="balance_sheet_identity",
            status="not_applicable",
            detail=f"Cannot check Assets = Liabilities + Equity: missing {', '.join(missing)} for {period}.",
        )

    difference = assets.amount - (liabilities.amount + equity.amount)
    threshold = materiality * max(abs(assets.amount), Decimal(1))
    status = "passed" if abs(difference) <= threshold else "blocked"
    return ReconciliationCheck(
        name="balance_sheet_identity",
        status=status,
        detail=f"Assets ({assets.amount}) vs Liabilities+Equity ({liabilities.amount + equity.amount}) for {period}.",
        difference=str(difference),
        sources=[assets.source_locator(), liabilities.source_locator(), equity.source_locator()],
    )


def check_gross_profit(facts: list[cm.Fact], period: str, entity: str | None = None, materiality: Decimal = DEFAULT_MATERIALITY_THRESHOLD) -> ReconciliationCheck:
    revenue = cm.find(facts, canonical_account="revenue", period=period, entity=entity)
    cost_of_sales = cm.find(facts, canonical_account="cost_of_sales", period=period, entity=entity)
    gross_profit = cm.find(facts, canonical_account="gross_profit", period=period, entity=entity)

    if not (revenue and cost_of_sales and gross_profit):
        missing = [n for n, f in [("revenue", revenue), ("cost_of_sales", cost_of_sales), ("gross_profit", gross_profit)] if f is None]
        return ReconciliationCheck(
            name="gross_profit_identity",
            status="not_applicable",
            detail=f"Cannot check Gross Profit = Revenue - Cost of Sales: missing {', '.join(missing)} for {period}.",
        )

    expected = revenue.amount - cost_of_sales.amount
    difference = gross_profit.amount - expected
    threshold = materiality * max(abs(revenue.amount), Decimal(1))
    status = "passed" if abs(difference) <= threshold else "warning"
    return ReconciliationCheck(
        name="gross_profit_identity",
        status=status,
        detail=f"Reported gross profit ({gross_profit.amount}) vs Revenue-COGS ({expected}) for {period}.",
        difference=str(difference),
        sources=[revenue.source_locator(), cost_of_sales.source_locator(), gross_profit.source_locator()],
    )


def check_cash_flow_tie_out(facts: list[cm.Fact], period: str, entity: str | None = None, materiality: Decimal = DEFAULT_MATERIALITY_THRESHOLD) -> ReconciliationCheck:
    beginning = cm.find(facts, canonical_account="cash_beginning", period=period, entity=entity)
    ending = cm.find(facts, canonical_account="cash_ending", period=period, entity=entity)
    operating = cm.find(facts, canonical_account="operating_cash_flow", period=period, entity=entity)

    if not (beginning and ending and operating):
        missing = [n for n, f in [("cash_beginning", beginning), ("cash_ending", ending), ("operating_cash_flow", operating)] if f is None]
        return ReconciliationCheck(
            name="cash_flow_tie_out",
            status="not_applicable",
            detail=f"Cannot reconcile opening/closing cash: missing {', '.join(missing)} for {period}. "
            "Note: this check only sums operating cash flow; investing/financing lines are not modeled.",
        )

    expected_ending = beginning.amount + operating.amount
    difference = ending.amount - expected_ending
    threshold = materiality * max(abs(beginning.amount), Decimal(1))
    status = "passed" if abs(difference) <= threshold else "warning"
    return ReconciliationCheck(
        name="cash_flow_tie_out",
        status=status,
        detail=f"Ending cash ({ending.amount}) vs Beginning+Operating ({expected_ending}) for {period}. "
        "Investing/financing activities are not included in this check.",
        difference=str(difference),
        sources=[beginning.source_locator(), ending.source_locator(), operating.source_locator()],
    )


def run_all_checks(facts: list[cm.Fact], period: str, entity: str | None = None) -> list[ReconciliationCheck]:
    return [
        check_balance_sheet(facts, period, entity),
        check_gross_profit(facts, period, entity),
        check_cash_flow_tie_out(facts, period, entity),
    ]
