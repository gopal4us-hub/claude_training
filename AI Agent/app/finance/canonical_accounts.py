"""Alias map from common source-row labels to canonical account keys.

This is the normalization step referenced in CLAUDE.md section 3.1. Only
rows matching a known alias participate in formula-based KPI/reconciliation
calculations; unmatched rows are still stored and citable, but calculations
that need them will correctly report "missing" rather than guess.
"""
from __future__ import annotations

CANONICAL_ALIASES: dict[str, list[str]] = {
    "revenue": ["revenue", "total revenue", "net sales", "sales", "net revenue"],
    "cost_of_sales": ["cost of sales", "cogs", "cost of goods sold"],
    "gross_profit": ["gross profit"],
    "operating_expenses": ["operating expenses", "opex", "total operating expenses"],
    "depreciation_amortization": [
        "depreciation and amortization",
        "depreciation & amortization",
        "d&a",
    ],
    "ebitda": ["ebitda"],
    "ebit": ["ebit", "operating income", "operating profit"],
    "interest_expense": ["interest expense"],
    "tax_expense": ["income tax expense", "tax expense", "provision for income taxes"],
    "net_income": ["net income", "net profit", "profit for the period"],
    "cash": ["cash and cash equivalents", "cash"],
    "marketable_securities": ["marketable securities", "short-term investments"],
    "receivables": ["accounts receivable", "trade receivables", "receivables"],
    "current_assets": ["total current assets", "current assets"],
    "total_assets": ["total assets"],
    "current_liabilities": ["total current liabilities", "current liabilities"],
    "total_liabilities": ["total liabilities"],
    "interest_bearing_debt": [
        "short-term debt",
        "long-term debt",
        "total debt",
        "interest-bearing debt",
        "notes payable",
        "loans payable",
    ],
    "equity": [
        "total equity",
        "total stockholders equity",
        "shareholders equity",
        "total shareholders' equity",
    ],
    "cash_beginning": [
        "cash at beginning of period",
        "beginning cash balance",
        "cash, beginning of period",
    ],
    "cash_ending": [
        "cash at end of period",
        "ending cash balance",
        "cash, end of period",
    ],
    "operating_cash_flow": [
        "net cash from operating activities",
        "cash flow from operations",
        "net cash provided by operating activities",
    ],
}

_LABEL_TO_CANONICAL = {
    alias: canonical for canonical, aliases in CANONICAL_ALIASES.items() for alias in aliases
}


def canonicalize(raw_label: str) -> str | None:
    key = " ".join(raw_label.strip().lower().split())
    return _LABEL_TO_CANONICAL.get(key)
