#!/usr/bin/env python3
"""Lab 3 CLI entrypoint: score every transaction, audit the high-risk flags and
fraud_flag disagreements, and print an evaluation summary against
expected_high_risk_transactions.csv.

Usage:
    python scripts/run_lab03_fraud_risk.py
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.common.config import DEFAULT_SETTINGS_PATH, load_settings  # noqa: E402
from src.common.logging import get_logger  # noqa: E402
from src.detection.label_review import find_fraud_flag_disagreements  # noqa: E402
from src.detection.risk_scoring import score_transactions, to_audit_frame  # noqa: E402
from src.evaluation.ground_truth import evaluate_rule  # noqa: E402
from src.governance.audit import RISK_MODEL_VERSION, append_audit_records  # noqa: E402
from src.ingestion.loaders import load_accounts, load_customers, load_transactions  # noqa: E402
from src.validation.run_data_quality import run_all_checks  # noqa: E402

logger = get_logger(__name__)


def main() -> None:
    settings = load_settings(DEFAULT_SETTINGS_PATH)

    customers = load_customers(settings.data.customers)
    accounts = load_accounts(settings.data.accounts)
    transactions = load_transactions(settings.data.transactions)
    logger.info(
        "loaded datasets",
        extra={
            "customer_count": len(customers),
            "account_count": len(accounts),
            "transaction_count": len(transactions),
        },
    )

    anomaly_flags = run_all_checks(transactions, accounts, customers, settings)
    scored = score_transactions(transactions, customers, anomaly_flags, settings.risk_scoring)

    high_risk_records = append_audit_records(
        to_audit_frame(scored), settings.audit_log_path, rule_version=RISK_MODEL_VERSION
    )

    disagreements = find_fraud_flag_disagreements(scored, transactions)
    disagreement_records = append_audit_records(
        disagreements.drop(columns=["is_high_risk", "fraud_flag"]),
        settings.audit_log_path,
        rule_version=RISK_MODEL_VERSION,
    )
    logger.info(
        "audit log updated",
        extra={
            "high_risk_records_written": high_risk_records,
            "disagreement_records_written": disagreement_records,
        },
    )

    expected_high_risk_path = settings.expected_outputs_dir / "expected_high_risk_transactions.csv"
    high_risk_ids = set(scored.loc[scored["is_high_risk"], "transaction_id"])
    result = evaluate_rule("high_risk_transactions", high_risk_ids, expected_high_risk_path)

    header = f"{'Rule':28} {'Flagged':>8} {'TP':>6} {'FP':>6} {'FN':>6} {'Precision':>10} {'Recall':>8} {'F1':>6}"
    print(header)
    print("-" * len(header))
    print(
        f"{'high_risk_transactions':28} {len(high_risk_ids):>8} "
        f"{result.true_positives:>6} {result.false_positives:>6} {result.false_negatives:>6} "
        f"{result.precision:>10.3f} {result.recall:>8.3f} {result.f1:>6.3f}"
    )

    print(
        f"\n{len(disagreements)} transaction(s) where the derived risk classification "
        "disagrees with the recorded fraud_flag label (BR-011) - written to the audit "
        "log as FRAUD-FLAG-DISAGREEMENT for human review, not auto-corrected."
    )
    print(
        "\nNote: this scoring model is calibrated (not an exact match) against "
        "expected_high_risk_transactions.csv by design - chasing a perfect score would "
        "mean fitting the synthetic generator's noise rather than a justified, "
        "explainable rule set. Precision/recall above are the honest result."
    )
    print(
        "\nNote: ruff/black/mypy are not installed in this environment - style/type "
        "gates from CLAUDE.md S4 were not executed against this code."
    )


if __name__ == "__main__":
    main()
