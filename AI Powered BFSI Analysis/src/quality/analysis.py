"""Descriptive test-quality analysis (Lab 5) - explicitly *not* anomaly
detection: failure rate by test_module (9.7%-15.8%), test_type
(11.2%-16.5%), and priority (11.8%-13.1%) is roughly uniform in this
dataset, so this is reported as a plain frequency/rate ranking, not
flagged as an anomaly (same treatment as Lab 4's recurring error codes).
"""

from __future__ import annotations

import pandas as pd


def rank_failure_hotspots(test_cases: pd.DataFrame, top_n: int) -> pd.DataFrame:
    """Failure count and failure rate by (test_module, test_type), sorted by
    rate descending and capped at ``top_n`` rows. Descriptive ranking only.
    """
    grouped = test_cases.groupby(["test_module", "test_type"])
    total = grouped.size().rename("total_count")
    failed = (
        test_cases.loc[test_cases["execution_status"] == "FAIL"]
        .groupby(["test_module", "test_type"])
        .size()
        .rename("failure_count")
    )
    summary = pd.concat([total, failed], axis=1).fillna(0)
    summary["failure_count"] = summary["failure_count"].astype(int)
    summary["failure_rate"] = summary["failure_count"] / summary["total_count"]
    summary = summary.reset_index()
    return summary.sort_values("failure_rate", ascending=False).head(top_n).reset_index(
        drop=True
    )
