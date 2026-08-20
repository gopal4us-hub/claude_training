"""Landing tab: flagged-row counts across every lab plus the evaluation
table against ground truth. Every number here is sourced live from the
pipeline / evaluate_rule - nothing is hand-typed (CLAUDE.md S5.5)."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.common.config import Settings
from src.dashboard.data import (
    load_evaluation_results,
    load_lab02_data_quality_flags,
    load_lab03_risk_scores,
    load_lab04_incident_flags,
    load_lab05_quality_flags,
)


def render(settings: Settings) -> None:
    st.subheader("Flagged-row counts by lab")

    lab02 = load_lab02_data_quality_flags(settings)
    lab03 = load_lab03_risk_scores(settings)
    lab04 = load_lab04_incident_flags(settings)
    lab05 = load_lab05_quality_flags(settings)

    columns = st.columns(4)
    with columns[0]:
        st.metric("Lab 2: data-quality flags", sum(len(frame) for frame in lab02.values()))
    with columns[1]:
        st.metric("Lab 3: high-risk transactions", int(lab03["is_high_risk"].sum()))
    with columns[2]:
        st.metric("Lab 4: incident/API flags", sum(len(frame) for frame in lab04.values()))
    with columns[3]:
        st.metric("Lab 5: failed test cases", len(lab05["failed_test_cases"]))

    st.divider()
    st.subheader("Detection quality vs. ground truth")
    st.caption(
        "Every row below is scored against a real expected_outputs/*.csv file "
        "(src.evaluation.ground_truth.evaluate_rule) - CLAUDE.md S5.5: no "
        "detection logic ships without an evaluation result, and none is "
        "fabricated."
    )
    results = load_evaluation_results(settings)
    evaluation_frame = pd.DataFrame(
        {
            "rule": [result.rule_name for result in results],
            "true_positives": [result.true_positives for result in results],
            "false_positives": [result.false_positives for result in results],
            "false_negatives": [result.false_negatives for result in results],
            "precision": [round(result.precision, 3) for result in results],
            "recall": [round(result.recall, 3) for result in results],
            "f1": [round(result.f1, 3) for result in results],
        }
    )
    st.dataframe(evaluation_frame, width="stretch", hide_index=True)
