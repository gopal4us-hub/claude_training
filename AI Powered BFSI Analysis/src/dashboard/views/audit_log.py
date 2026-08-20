"""Read-only tail view of the append-only audit log.

CLAUDE.md S7: audit logs are append-only - never allow a code path that
edits or deletes audit history. This view only reads the file; no widget
here can modify it. Entries are written by the Lab 2-5 CLI scripts when they
run (scripts/run_lab0{2,3,4,5}_*.py), not by this dashboard - the dashboard
recomputes the same rule/score output for display without writing a second
audit record per view, since Streamlit reruns this script on every widget
interaction and that would duplicate entries on every click.
"""

from __future__ import annotations

import json

import pandas as pd
import streamlit as st

from src.common.config import Settings


def render(settings: Settings) -> None:
    st.caption(
        "Read-only. Entries below are written by the Lab 2-5 CLI scripts when "
        "they run, not by this dashboard - if this looks empty or stale, run "
        "the relevant `scripts/run_lab0*.py` script first."
    )

    log_path = settings.audit_log_path
    if not log_path.exists():
        st.info(f"No audit log found yet at {log_path}.")
        return

    tail_line_count = st.slider("Show last N records", min_value=10, max_value=500, value=50)
    lines = log_path.read_text(encoding="utf-8").splitlines()
    records = [json.loads(line) for line in lines[-tail_line_count:]]
    st.write(f"Showing {len(records)} of {len(lines)} total audit records.")
    st.dataframe(pd.DataFrame(records), width="stretch", hide_index=True)
