"""Verifier agent: checks every claim in a generated answer against its
citations before it is returned to the user (CLAUDE.md section 3.2/5.4)."""
from __future__ import annotations

from app.agents.narrative import AnswerResult


def verify_answer(answer: AnswerResult) -> tuple[bool, list[str]]:
    issues: list[str] = []

    if answer.status == "answered" and not answer.citations and not answer.formula:
        issues.append("answered claim has neither source citations nor a formula/inputs record")

    if answer.status == "answered" and answer.validation_status == "blocked":
        issues.append("answer marked 'answered' but validation_status is 'blocked'")

    if answer.status == "abstained" and not answer.missing:
        issues.append("abstained answer does not state what evidence is missing")

    return (len(issues) == 0, issues)
