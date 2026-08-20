"""Score detection output against the supplied ground-truth answer files.

CLAUDE.md S5.5: "Detection quality is measured against the supplied business
rules and answer files; precision/recall/false-positive metrics shown ...  Do not
ship detection logic without an evaluation result."
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd


@dataclass(frozen=True)
class EvaluationResult:
    rule_name: str
    true_positives: int
    false_positives: int
    false_negatives: int

    @property
    def precision(self) -> float:
        denominator = self.true_positives + self.false_positives
        return self.true_positives / denominator if denominator else 1.0

    @property
    def recall(self) -> float:
        denominator = self.true_positives + self.false_negatives
        return self.true_positives / denominator if denominator else 1.0

    @property
    def f1(self) -> float:
        if self.precision + self.recall == 0:
            return 0.0
        return 2 * self.precision * self.recall / (self.precision + self.recall)


def load_expected_ids(expected_csv_path: Path, id_column: str = "transaction_id") -> set[str]:
    return set(pd.read_csv(expected_csv_path)[id_column])


def evaluate_rule(
    rule_name: str,
    flagged_ids: set[str],
    expected_csv_path: Path,
    id_column: str = "transaction_id",
) -> EvaluationResult:
    """Compare a rule's flagged IDs against a ground-truth file."""
    expected_ids = load_expected_ids(expected_csv_path, id_column=id_column)
    true_positives = len(flagged_ids & expected_ids)
    false_positives = len(flagged_ids - expected_ids)
    false_negatives = len(expected_ids - flagged_ids)
    return EvaluationResult(
        rule_name=rule_name,
        true_positives=true_positives,
        false_positives=false_positives,
        false_negatives=false_negatives,
    )
