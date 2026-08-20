"""Verifies the correct behavior for missing/insufficient evidence is
abstention, never a guessed number (CLAUDE.md sections 2, 8, 16)."""
from decimal import Decimal

from app.agents.narrative import answer_question
from app.agents.verifier import verify_answer
from app.finance import canonical_model as cm


def _fact(canonical_account, period, amount, entity="Acme"):
    return cm.Fact(
        entity=entity,
        statement_type="income_statement",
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


def test_abstains_when_kpi_input_missing():
    facts = [_fact("revenue", "2025-Q1", "1000")]
    answer = answer_question("What was the gross margin in 2025-Q1?", facts)
    assert answer.status == "abstained"
    assert answer.missing
    assert "gross_profit" in " ".join(answer.missing)


def test_abstains_when_period_not_in_evidence():
    facts = [_fact("revenue", "2025-Q1", "1000")]
    answer = answer_question("What was revenue in 2030-Q1?", facts)
    assert answer.status == "abstained"


def test_abstains_when_question_unrecognized():
    facts = [_fact("revenue", "2025-Q1", "1000")]
    answer = answer_question("What is the meaning of life?", facts)
    assert answer.status == "abstained"
    assert "recognizable KPI or account" in answer.missing[0]


def test_answered_question_passes_verification():
    facts = [_fact("revenue", "2025-Q1", "1000")]
    answer = answer_question("What was revenue in 2025-Q1?", facts)
    assert answer.status == "answered"
    verified, issues = verify_answer(answer)
    assert verified
    assert issues == []


def test_abstained_answer_passes_verification():
    facts = [_fact("revenue", "2025-Q1", "1000")]
    answer = answer_question("What was net income in 2025-Q1?", facts)
    assert answer.status == "abstained"
    verified, issues = verify_answer(answer)
    assert verified
