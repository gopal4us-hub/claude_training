"""Unit tests for src.evaluation.ground_truth's EvaluationResult properties -
specifically the empty-denominator and zero-precision-and-recall edge cases
that no existing Lab 2-4 fixture happens to exercise.
"""

from __future__ import annotations

import pytest

from src.evaluation.ground_truth import EvaluationResult


class TestEvaluationResult:
    def test_precision_is_one_when_nothing_was_flagged(self) -> None:
        result = EvaluationResult(
            rule_name="r", true_positives=0, false_positives=0, false_negatives=5
        )
        assert result.precision == 1.0

    def test_recall_is_one_when_nothing_was_expected(self) -> None:
        result = EvaluationResult(
            rule_name="r", true_positives=0, false_positives=5, false_negatives=0
        )
        assert result.recall == 1.0

    def test_f1_is_zero_when_precision_and_recall_are_both_zero(self) -> None:
        result = EvaluationResult(
            rule_name="r", true_positives=0, false_positives=3, false_negatives=3
        )
        assert result.precision == 0.0
        assert result.recall == 0.0
        assert result.f1 == 0.0

    def test_f1_harmonic_mean_of_nonzero_precision_and_recall(self) -> None:
        result = EvaluationResult(
            rule_name="r", true_positives=8, false_positives=2, false_negatives=2
        )
        assert result.precision == 0.8
        assert result.recall == 0.8
        assert result.f1 == pytest.approx(0.8)
