"""Deterministic, templated grounded Q&A (CLAUDE.md section 3.2/8, 'Ask Finance').

No LLM is called. The question text is matched against known KPI keys/labels,
canonical account names, and periods present in the evidence; if a
confident match with all required inputs isn't found, the engine abstains
and states exactly what is missing rather than guessing.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.finance import canonical_model as cm
from app.finance import kpi as kpi_engine
from app.finance.canonical_accounts import CANONICAL_ALIASES
from app.finance.formula_registry import FORMULAS

_PERIOD_RE = re.compile(r"\b(20\d{2}(?:-(?:Q[1-4]|1[0-2]|0[1-9]))?)\b", re.IGNORECASE)


@dataclass
class Citation:
    text: str


@dataclass
class AnswerResult:
    status: str  # answered, abstained
    answer_text: str
    citations: list[Citation] = field(default_factory=list)
    formula: str | None = None
    inputs: list[dict] = field(default_factory=list)
    validation_status: str = "passed"
    confidence: str = "high"
    missing: list[str] = field(default_factory=list)


def _find_kpi_match(question: str) -> str | None:
    q = question.lower()
    for key, spec in FORMULAS.items():
        if key.replace("_", " ") in q or spec.label.lower() in q:
            return key
    return None


def _find_account_match(question: str) -> str | None:
    q = question.lower()
    for canonical, aliases in CANONICAL_ALIASES.items():
        for alias in aliases:
            if alias in q:
                return canonical
    return None


def _find_periods(question: str, available_periods: list[str]) -> list[str]:
    tokens = _PERIOD_RE.findall(question)
    return [p for p in available_periods if any(p == t or p.startswith(t) for t in tokens)]


def answer_question(
    question: str,
    facts: list[cm.Fact],
    entity: str | None = None,
    scenario: str = "actual",
) -> AnswerResult:
    available_periods = cm.periods_present(facts)
    matched_periods = _find_periods(question, available_periods)

    kpi_key = _find_kpi_match(question)
    account_key = _find_account_match(question)

    if not kpi_key and not account_key:
        return AnswerResult(
            status="abstained",
            answer_text=(
                "I can't answer this from the uploaded evidence: I didn't recognize a known KPI or "
                "account in the question. Recognized KPIs: "
                + ", ".join(spec.label for spec in FORMULAS.values())
                + ". Recognized accounts: "
                + ", ".join(sorted(CANONICAL_ALIASES))
                + "."
            ),
            validation_status="blocked",
            confidence="low",
            missing=["recognizable KPI or account name in the question"],
        )

    if not matched_periods:
        return AnswerResult(
            status="abstained",
            answer_text=(
                "I recognized the topic but not a period covered by the uploaded evidence. "
                f"Periods available: {', '.join(available_periods) if available_periods else 'none'}. "
                "Please specify one of these periods."
            ),
            validation_status="blocked",
            confidence="low",
            missing=["a period present in the evidence"],
        )

    period = matched_periods[0]

    if kpi_key:
        prior_period = None
        periods_sorted = sorted(available_periods)
        if period in periods_sorted:
            idx = periods_sorted.index(period)
            if idx > 0:
                prior_period = periods_sorted[idx - 1]
        result = kpi_engine.compute_kpi(kpi_key, facts, period, prior_period, entity, scenario)
        if result.status == "not_computable":
            return AnswerResult(
                status="abstained",
                answer_text=(
                    f"I can't compute {result.label} for {period}: missing "
                    + "; ".join(result.missing)
                    + "."
                ),
                formula=result.formula,
                validation_status="blocked",
                confidence="low",
                missing=result.missing,
            )
        citations = [Citation(text=f"{i.canonical_account}={i.value} ({i.source_locator})") for i in result.inputs]
        return AnswerResult(
            status="answered",
            answer_text=(
                f"{result.label} for {period} ({scenario}) is {result.value} "
                f"[{result.currency or 'currency unknown'}, unit={result.unit or '1'}]."
            ),
            citations=citations,
            formula=result.formula,
            inputs=[{"name": i.name, "account": i.canonical_account, "value": i.value, "source": i.source_locator} for i in result.inputs],
            validation_status="passed",
            confidence="high",
        )

    # account_key branch
    fact = cm.find(facts, canonical_account=account_key, period=period, scenario=scenario, entity=entity)
    if fact is None:
        return AnswerResult(
            status="abstained",
            answer_text=f"I don't have a value for '{account_key}' in {period}/{scenario} in the uploaded evidence.",
            validation_status="blocked",
            confidence="low",
            missing=[f"{account_key} for {period}/{scenario}"],
        )
    return AnswerResult(
        status="answered",
        answer_text=f"{account_key.replace('_', ' ').title()} for {period} ({scenario}) is {fact.amount} {fact.currency} (unit={fact.unit}).",
        citations=[Citation(text=fact.source_locator())],
        validation_status="passed",
        confidence="high",
    )
