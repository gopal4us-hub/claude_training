"""Resolves formula inputs from canonical facts and computes KPIs.

Never fabricates a value: if a required input is missing for a period, the
KPI is reported as `not_computable` with the exact missing accounts, per
CLAUDE.md sections 2 and 6.1.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

from app.finance import canonical_model as cm
from app.finance.formula_registry import FORMULAS, REGISTRY_VERSION

# For each formula, map its abstract input name to (canonical_account, period_offset).
# period_offset 0 = the requested period, -1 = the immediately preceding period in
# the caller-supplied period list, "avg(-1,0)" = average of prior and current period.
_INPUT_MAP: dict[str, dict[str, tuple]] = {
    "revenue_growth": {"revenue_current": ("revenue", 0), "revenue_prior": ("revenue", -1)},
    "gross_margin": {"gross_profit": ("gross_profit", 0), "revenue": ("revenue", 0)},
    "ebitda_margin": {"ebitda": ("ebitda", 0), "revenue": ("revenue", 0)},
    "operating_margin": {"ebit": ("ebit", 0), "revenue": ("revenue", 0)},
    "net_margin": {"net_income": ("net_income", 0), "revenue": ("revenue", 0)},
    "current_ratio": {"current_assets": ("current_assets", 0), "current_liabilities": ("current_liabilities", 0)},
    "quick_ratio": {
        "cash": ("cash", 0),
        "marketable_securities": ("marketable_securities", 0),
        "receivables": ("receivables", 0),
        "current_liabilities": ("current_liabilities", 0),
    },
    "debt_to_equity": {"interest_bearing_debt": ("interest_bearing_debt", 0), "equity": ("equity", 0)},
    "roa": {"net_income": ("net_income", 0), "average_total_assets": ("total_assets", "avg")},
    "roe": {"net_income": ("net_income", 0), "average_equity": ("equity", "avg")},
    "operating_cash_conversion": {"operating_cash_flow": ("operating_cash_flow", 0), "ebitda": ("ebitda", 0)},
}


@dataclass
class KpiInput:
    name: str
    canonical_account: str
    value: str
    source_locator: str


@dataclass
class KpiResult:
    key: str
    label: str
    formula: str
    period: str
    scenario: str
    currency: str | None
    unit: str | None
    value: str | None
    status: str  # computed, not_computable
    rounding: str
    inputs: list[KpiInput] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    registry_version: str = REGISTRY_VERSION


def compute_kpi(
    key: str,
    facts: list[cm.Fact],
    period: str,
    prior_period: str | None,
    entity: str | None = None,
    scenario: str = "actual",
) -> KpiResult:
    spec = FORMULAS[key]
    mapping = _INPUT_MAP[key]

    resolved: dict[str, Decimal] = {}
    inputs: list[KpiInput] = []
    missing: list[str] = []
    currency = None
    unit = None

    for input_name, (canonical_account, offset) in mapping.items():
        if offset == "avg":
            current_fact = cm.find(facts, canonical_account=canonical_account, period=period, scenario=scenario, entity=entity)
            prior_fact = (
                cm.find(facts, canonical_account=canonical_account, period=prior_period, scenario=scenario, entity=entity)
                if prior_period
                else None
            )
            if current_fact is None or prior_fact is None:
                missing.append(f"{input_name} (needs {canonical_account} for {period} and {prior_period})")
                continue
            resolved[input_name] = (current_fact.amount + prior_fact.amount) / Decimal(2)
            inputs.append(KpiInput(input_name, canonical_account, str(current_fact.amount), current_fact.source_locator()))
            inputs.append(KpiInput(input_name + "_prior", canonical_account, str(prior_fact.amount), prior_fact.source_locator()))
            currency = currency or current_fact.currency
            unit = unit or current_fact.unit
        else:
            target_period = period if offset == 0 else prior_period
            if offset != 0 and not prior_period:
                missing.append(f"{input_name} (needs {canonical_account} for a prior period, none supplied)")
                continue
            fact = cm.find(facts, canonical_account=canonical_account, period=target_period, scenario=scenario, entity=entity)
            if fact is None:
                missing.append(f"{input_name} (needs {canonical_account} for {target_period})")
                continue
            resolved[input_name] = fact.amount
            inputs.append(KpiInput(input_name, canonical_account, str(fact.amount), fact.source_locator()))
            currency = currency or fact.currency
            unit = unit or fact.unit

    if missing:
        return KpiResult(
            key=key,
            label=spec.label,
            formula=spec.formula,
            period=period,
            scenario=scenario,
            currency=currency,
            unit=unit,
            value=None,
            status="not_computable",
            rounding=spec.rounding,
            inputs=inputs,
            missing=missing,
        )

    value = spec.compute(resolved)
    if value is None:
        missing.append("division by zero in denominator")
        return KpiResult(
            key=key,
            label=spec.label,
            formula=spec.formula,
            period=period,
            scenario=scenario,
            currency=currency,
            unit=unit,
            value=None,
            status="not_computable",
            rounding=spec.rounding,
            inputs=inputs,
            missing=missing,
        )

    return KpiResult(
        key=key,
        label=spec.label,
        formula=spec.formula,
        period=period,
        scenario=scenario,
        currency=currency,
        unit=unit,
        value=str(value),
        status="computed",
        rounding=spec.rounding,
        inputs=inputs,
    )


def compute_all(
    facts: list[cm.Fact],
    period: str,
    prior_period: str | None,
    entity: str | None = None,
    scenario: str = "actual",
) -> list[KpiResult]:
    return [compute_kpi(key, facts, period, prior_period, entity, scenario) for key in FORMULAS]
