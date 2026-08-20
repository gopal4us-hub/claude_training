"""Explicit-state orchestrator: normalize -> reconcile -> compute (CLAUDE.md section 3.1).

upload and extraction happen in the API upload/analysis routes (which call the
gate functions directly); this module covers normalization onward.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from app.agents.gates import GateResult, integrity_gate
from app.finance import canonical_model as cm
from app.finance import kpi as kpi_engine
from app.finance import reconciliation
from app.finance import variance as variance_engine
from app.finance.canonical_accounts import canonicalize
from app.finance.formula_registry import FORMULAS
from app.parsers.common import RawRow


def normalize_rows(
    raw_rows: list[RawRow], source_file_id: str, source_filename: str
) -> tuple[list[cm.Fact], list[str]]:
    facts: list[cm.Fact] = []
    warnings: list[str] = []
    for row in raw_rows:
        if row.amount is None:
            warnings.append(f"skipped {source_filename}/{row.sheet_or_page}/{row.cell_or_row}: {'; '.join(row.warnings) or 'no amount'}")
            continue
        facts.append(
            cm.Fact(
                entity=row.entity,
                statement_type=row.statement_type,
                account=row.account_label,
                canonical_account=canonicalize(row.account_label),
                period=row.period,
                scenario=row.scenario,
                currency=row.currency,
                unit=row.unit,
                amount=row.amount,
                source_file_id=source_file_id,
                source_filename=source_filename,
                sheet_or_page=row.sheet_or_page,
                cell_or_row=row.cell_or_row,
            )
        )
    return facts, warnings


@dataclass
class AnalysisResult:
    period: str
    prior_period: str | None
    entity: str | None
    kpis: list = field(default_factory=list)
    reconciliation: list = field(default_factory=list)
    validation_status: str = "passed"
    gate_results: list[GateResult] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    cross_file_conflicts: list[str] = field(default_factory=list)


def detect_cross_file_conflicts(facts: list[cm.Fact]) -> list[str]:
    """Same entity/account/period/scenario reported with different amounts
    across source files - flagged, never silently averaged or overridden."""
    seen: dict[tuple, cm.Fact] = {}
    conflicts = []
    for fact in facts:
        if fact.canonical_account is None:
            continue
        key = (fact.entity, fact.canonical_account, fact.period, fact.scenario)
        if key in seen and seen[key].amount != fact.amount and seen[key].source_file_id != fact.source_file_id:
            conflicts.append(
                f"{fact.canonical_account} for {fact.entity}/{fact.period}/{fact.scenario}: "
                f"{seen[key].amount} ({seen[key].source_locator()}) vs {fact.amount} ({fact.source_locator()})"
            )
        else:
            seen[key] = fact
    return conflicts


def run_analysis(
    facts: list[cm.Fact],
    period: str,
    prior_period: str | None = None,
    entity: str | None = None,
) -> AnalysisResult:
    result = AnalysisResult(period=period, prior_period=prior_period, entity=entity)

    conflicts = detect_cross_file_conflicts(facts)
    result.cross_file_conflicts = conflicts

    result.kpis = kpi_engine.compute_all(facts, period, prior_period, entity)
    result.reconciliation = reconciliation.run_all_checks(facts, period, entity)

    gate = integrity_gate(result.reconciliation)
    result.gate_results.append(gate)

    if conflicts:
        result.gate_results.append(
            GateResult(gate="cross_file_conflict", status="warning", reasons=conflicts)
        )

    statuses = [g.status for g in result.gate_results]
    if "blocked" in statuses:
        result.validation_status = "blocked"
    elif "warning" in statuses:
        result.validation_status = "warning"
    else:
        result.validation_status = "passed"

    return result


def compute_variance_report(
    facts: list[cm.Fact],
    period: str,
    actual_scenario: str = "actual",
    baseline_scenario: str = "budget",
    entity: str | None = None,
) -> list[variance_engine.VarianceResult]:
    from app.finance.canonical_accounts import CANONICAL_ALIASES

    return [
        variance_engine.compute_variance(facts, account, period, actual_scenario, baseline_scenario, entity)
        for account in CANONICAL_ALIASES
    ]
