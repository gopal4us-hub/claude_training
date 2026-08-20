"""Lab 5 test-quality tab: failed test cases plus the descriptive failure-
hotspot ranking (not an anomaly flag - failure rate is roughly uniform across
modules/types/priorities in this dataset)."""

from __future__ import annotations

import streamlit as st

from src.common.config import Settings
from src.dashboard.data import load_lab05_quality_flags, load_test_case_frame
from src.quality.analysis import rank_failure_hotspots


def render(settings: Settings) -> None:
    flags = load_lab05_quality_flags(settings)
    failed = flags["failed_test_cases"]
    st.subheader(f"Failed test cases — {len(failed)} flagged")
    st.dataframe(failed, width="stretch", hide_index=True)

    st.divider()
    st.subheader("Failure-hotspot ranking (descriptive, not an anomaly flag)")
    st.caption(
        "Failure rate by (test_module, test_type) is roughly uniform in this "
        "dataset - this is a plain ranking, not a threshold-based anomaly."
    )
    test_cases = load_test_case_frame(settings)
    st.dataframe(
        rank_failure_hotspots(test_cases, settings.quality.hotspot_top_n),
        width="stretch",
        hide_index=True,
    )
