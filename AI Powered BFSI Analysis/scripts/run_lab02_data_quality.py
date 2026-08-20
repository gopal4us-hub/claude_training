#!/usr/bin/env python3
"""Lab 2 CLI entrypoint: run every data-quality rule, audit the flags, and print
an evaluation summary against expected_outputs/ ground truth.

Usage:
    python scripts/run_lab02_data_quality.py
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.common.config import DEFAULT_SETTINGS_PATH, load_settings  # noqa: E402
from src.common.logging import get_logger  # noqa: E402
from src.evaluation.ground_truth import evaluate_rule  # noqa: E402
from src.governance.audit import append_audit_records  # noqa: E402
from src.ingestion.loaders import load_accounts, load_customers, load_transactions  # noqa: E402
from src.validation.run_data_quality import EXPECTED_OUTPUT_FILES, run_all_checks  # noqa: E402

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

    results = run_all_checks(transactions, accounts, customers, settings)

    total_audited = 0
    for rule_name, flagged in results.items():
        total_audited += append_audit_records(flagged, settings.audit_log_path)
    logger.info("audit log updated", extra={"records_written": total_audited})

    header = f"{'Rule':38} {'Flagged':>8} {'TP':>6} {'FP':>6} {'FN':>6} {'Precision':>10} {'Recall':>8} {'F1':>6}"
    print(header)
    print("-" * len(header))
    for rule_name, flagged in results.items():
        expected_file = EXPECTED_OUTPUT_FILES.get(rule_name)
        flagged_ids = set(flagged["transaction_id"])
        if expected_file is None:
            print(f"{rule_name:38} {len(flagged_ids):>8}   (no ground-truth file to score against)")
            continue
        result = evaluate_rule(
            rule_name, flagged_ids, settings.expected_outputs_dir / expected_file
        )
        print(
            f"{rule_name:38} {len(flagged_ids):>8} "
            f"{result.true_positives:>6} {result.false_positives:>6} {result.false_negatives:>6} "
            f"{result.precision:>10.3f} {result.recall:>8.3f} {result.f1:>6.3f}"
        )

    print(
        "\nNote: ruff/black/mypy are not installed in this environment - style/type "
        "gates from CLAUDE.md S4 were not executed against this code."
    )


if __name__ == "__main__":
    main()
