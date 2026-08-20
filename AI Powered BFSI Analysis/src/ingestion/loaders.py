"""Per-dataset CSV loaders that validate at the ingestion boundary.

CLAUDE.md S4: "validation runs at ingestion boundary - fail loud on schema
violations." Each loader reads the minimal column set Lab 2 needs, validates row
shape via src.ingestion.schemas, and returns a pandas DataFrame ready for the
validation layer.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.ingestion.schemas import (
    AccountRow,
    ApiLogRow,
    ApplicationLogRow,
    CustomerRow,
    IncidentRow,
    ReferenceDataRow,
    TestCaseRow,
    TransactionRow,
    validate_dataframe,
)


def _nan_to_none(frame: pd.DataFrame, column: str) -> None:
    """Replace NaN with Python ``None`` in-place so an Optional pydantic field
    validates - pydantic treats float('nan') as a value, not an absent one.

    Casts to ``object`` dtype first: pandas' default ``str`` column dtype
    silently coerces an assigned ``None`` back to ``NaN``.
    """
    column_values = frame[column].astype(object)
    frame[column] = column_values.where(column_values.notna(), None)


def load_customers(path: Path) -> pd.DataFrame:
    frame = pd.read_csv(path, usecols=["customer_id", "kyc_status", "risk_category"])
    validate_dataframe(frame, CustomerRow, dataset_name="customers")
    return frame


def load_accounts(path: Path) -> pd.DataFrame:
    # account_type is loaded for Lab 6's high-risk-transactions API - it's one
    # of the four risk-relevant fields approved for that response (CLAUDE.md
    # S6 data minimization: each field must be justified by the use case).
    frame = pd.read_csv(
        path, usecols=["account_id", "customer_id", "account_status", "account_type"]
    )
    validate_dataframe(frame, AccountRow, dataset_name="accounts")
    return frame


def load_transactions(path: Path) -> pd.DataFrame:
    frame = pd.read_csv(
        path,
        usecols=[
            "transaction_id",
            "account_id",
            "customer_id",
            "transaction_datetime",
            "transaction_amount",
            "currency",
            "transaction_status",
            "transaction_channel",
            "source_location",
            "destination_location",
            "fraud_flag",
        ],
    )
    validate_dataframe(frame, TransactionRow, dataset_name="transactions")
    frame["transaction_datetime"] = pd.to_datetime(frame["transaction_datetime"])
    return frame


def load_incidents(path: Path) -> pd.DataFrame:
    frame = pd.read_csv(
        path,
        usecols=[
            "incident_id",
            "application_module",
            "severity",
            "reported_datetime",
            "incident_status",
            "assigned_team",
            "root_cause",
            "resolved_datetime",
        ],
    )
    _nan_to_none(frame, "root_cause")
    _nan_to_none(frame, "resolved_datetime")
    validate_dataframe(frame, IncidentRow, dataset_name="incidents")
    frame["reported_datetime"] = pd.to_datetime(frame["reported_datetime"])
    frame["resolved_datetime"] = pd.to_datetime(frame["resolved_datetime"])
    return frame


def load_api_logs(path: Path) -> pd.DataFrame:
    frame = pd.read_csv(path, usecols=["log_id", "response_code", "response_time_ms"])
    validate_dataframe(frame, ApiLogRow, dataset_name="api_logs")
    return frame


def load_application_logs(path: Path) -> pd.DataFrame:
    frame = pd.read_csv(path, usecols=["log_id", "application_module", "error_code"])
    _nan_to_none(frame, "error_code")
    validate_dataframe(frame, ApplicationLogRow, dataset_name="application_logs")
    return frame


def load_reference_data(path: Path) -> pd.DataFrame:
    frame = pd.read_csv(
        path, usecols=["reference_type", "code", "description", "attribute_1"]
    )
    _nan_to_none(frame, "attribute_1")
    validate_dataframe(frame, ReferenceDataRow, dataset_name="reference_data")
    return frame


def load_test_cases(path: Path) -> pd.DataFrame:
    frame = pd.read_csv(
        path,
        usecols=["test_case_id", "test_module", "test_type", "priority", "execution_status"],
    )
    validate_dataframe(frame, TestCaseRow, dataset_name="test_cases")
    return frame
