"""Versioned KPI formula registry (CLAUDE.md section 6.1).

Every formula declares its required canonical inputs, a human-readable
formula string, a rounding rule, and a pure compute function operating on
`decimal.Decimal`. Division-by-zero and missing inputs are handled by the
caller (finance/kpi.py), never silently coerced here.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Callable

REGISTRY_VERSION = "1.0.0"

ROUNDING = ROUND_HALF_UP
DECIMAL_PLACES = Decimal("0.0001")


@dataclass(frozen=True)
class FormulaSpec:
    key: str
    label: str
    formula: str
    required: tuple[str, ...]
    rounding: str
    compute: Callable[[dict[str, Decimal]], Decimal | None]


def _safe_div(numerator: Decimal, denominator: Decimal) -> Decimal | None:
    if denominator == 0:
        return None
    return (numerator / denominator).quantize(DECIMAL_PLACES, rounding=ROUNDING)


FORMULAS: dict[str, FormulaSpec] = {
    "revenue_growth": FormulaSpec(
        key="revenue_growth",
        label="Revenue growth",
        formula="(Current revenue / Prior revenue) - 1",
        required=("revenue_current", "revenue_prior"),
        rounding="4 decimal places, round-half-up",
        compute=lambda i: (
            None if i["revenue_prior"] == 0 else (i["revenue_current"] / i["revenue_prior"] - 1).quantize(DECIMAL_PLACES, rounding=ROUNDING)
        ),
    ),
    "gross_margin": FormulaSpec(
        key="gross_margin",
        label="Gross margin",
        formula="Gross profit / Revenue",
        required=("gross_profit", "revenue"),
        rounding="4 decimal places, round-half-up",
        compute=lambda i: _safe_div(i["gross_profit"], i["revenue"]),
    ),
    "ebitda_margin": FormulaSpec(
        key="ebitda_margin",
        label="EBITDA margin",
        formula="EBITDA / Revenue",
        required=("ebitda", "revenue"),
        rounding="4 decimal places, round-half-up",
        compute=lambda i: _safe_div(i["ebitda"], i["revenue"]),
    ),
    "operating_margin": FormulaSpec(
        key="operating_margin",
        label="Operating margin",
        formula="EBIT / Revenue",
        required=("ebit", "revenue"),
        rounding="4 decimal places, round-half-up",
        compute=lambda i: _safe_div(i["ebit"], i["revenue"]),
    ),
    "net_margin": FormulaSpec(
        key="net_margin",
        label="Net margin",
        formula="Net income / Revenue",
        required=("net_income", "revenue"),
        rounding="4 decimal places, round-half-up",
        compute=lambda i: _safe_div(i["net_income"], i["revenue"]),
    ),
    "current_ratio": FormulaSpec(
        key="current_ratio",
        label="Current ratio",
        formula="Current assets / Current liabilities",
        required=("current_assets", "current_liabilities"),
        rounding="4 decimal places, round-half-up",
        compute=lambda i: _safe_div(i["current_assets"], i["current_liabilities"]),
    ),
    "quick_ratio": FormulaSpec(
        key="quick_ratio",
        label="Quick ratio",
        formula="(Cash + marketable securities + receivables) / Current liabilities",
        required=("cash", "marketable_securities", "receivables", "current_liabilities"),
        rounding="4 decimal places, round-half-up",
        compute=lambda i: _safe_div(
            i["cash"] + i["marketable_securities"] + i["receivables"], i["current_liabilities"]
        ),
    ),
    "debt_to_equity": FormulaSpec(
        key="debt_to_equity",
        label="Debt-to-equity",
        formula="Interest-bearing debt / Equity",
        required=("interest_bearing_debt", "equity"),
        rounding="4 decimal places, round-half-up",
        compute=lambda i: _safe_div(i["interest_bearing_debt"], i["equity"]),
    ),
    "roa": FormulaSpec(
        key="roa",
        label="Return on assets (ROA)",
        formula="Net income / Average total assets",
        required=("net_income", "average_total_assets"),
        rounding="4 decimal places, round-half-up",
        compute=lambda i: _safe_div(i["net_income"], i["average_total_assets"]),
    ),
    "roe": FormulaSpec(
        key="roe",
        label="Return on equity (ROE)",
        formula="Net income / Average equity",
        required=("net_income", "average_equity"),
        rounding="4 decimal places, round-half-up",
        compute=lambda i: _safe_div(i["net_income"], i["average_equity"]),
    ),
    "operating_cash_conversion": FormulaSpec(
        key="operating_cash_conversion",
        label="Operating cash conversion",
        formula="Operating cash flow / EBITDA",
        required=("operating_cash_flow", "ebitda"),
        rounding="4 decimal places, round-half-up",
        compute=lambda i: _safe_div(i["operating_cash_flow"], i["ebitda"]),
    ),
}
