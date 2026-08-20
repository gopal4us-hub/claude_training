"""Row-level pydantic schemas for the ingestion boundary.

Only the columns Lab 2's validators actually need are modelled here (CLAUDE.md S6
data minimization - do not load full customer/account/transaction profiles "just in
case"). Schema validation checks *shape correctness* (required column present,
right type, parseable) - it is deliberately permissive on *business-rule*
correctness (negative amounts, unknown currencies, future dates), since those are
exactly the dirty rows Lab 2's validators exist to flag, not to reject at ingestion.
"""

from __future__ import annotations

from datetime import datetime

import pandas as pd
from pydantic import BaseModel, ValidationError


class SchemaValidationError(Exception):
    """Raised when one or more rows fail shape validation. Collects every failure
    rather than raising on the first one, so a single bad row doesn't hide the rest.
    """

    def __init__(self, dataset_name: str, row_errors: list[tuple[int, str]]) -> None:
        self.dataset_name = dataset_name
        self.row_errors = row_errors
        summary = "\n".join(f"  row {idx}: {msg}" for idx, msg in row_errors[:20])
        more = f"\n  ... and {len(row_errors) - 20} more" if len(row_errors) > 20 else ""
        super().__init__(
            f"{dataset_name}: {len(row_errors)} row(s) failed schema validation:\n{summary}{more}"
        )


class CustomerRow(BaseModel):
    customer_id: str
    kyc_status: str
    risk_category: str


class AccountRow(BaseModel):
    account_id: str
    customer_id: str
    account_status: str
    account_type: str


class TransactionRow(BaseModel):
    transaction_id: str
    account_id: str
    customer_id: str
    transaction_datetime: datetime
    transaction_amount: float
    currency: str
    transaction_status: str
    transaction_channel: str
    source_location: str
    destination_location: str
    fraud_flag: str


class IncidentRow(BaseModel):
    incident_id: str
    application_module: str
    severity: str
    reported_datetime: datetime
    incident_status: str
    assigned_team: str
    root_cause: str | None = None
    resolved_datetime: datetime | None = None


class ApiLogRow(BaseModel):
    log_id: str
    response_code: int
    response_time_ms: float


class ApplicationLogRow(BaseModel):
    log_id: str
    application_module: str
    error_code: str | None = None


class ReferenceDataRow(BaseModel):
    reference_type: str
    code: str
    description: str
    attribute_1: str | None = None


class TestCaseRow(BaseModel):
    test_case_id: str
    test_module: str
    test_type: str
    priority: str
    execution_status: str


def validate_dataframe(
    frame: pd.DataFrame, row_model: type[BaseModel], dataset_name: str
) -> None:
    """Validate every row of ``frame`` against ``row_model``.

    Raises:
        SchemaValidationError: if any row fails shape validation, listing every
            failing row rather than stopping at the first.
    """
    required_columns = set(row_model.model_fields)
    missing_columns = required_columns - set(frame.columns)
    if missing_columns:
        raise SchemaValidationError(
            dataset_name, [(-1, f"missing required column(s): {sorted(missing_columns)}")]
        )

    row_errors: list[tuple[int, str]] = []
    for row in frame[sorted(required_columns)].itertuples(index=True):
        row_dict = row._asdict()
        index = row_dict.pop("Index")
        try:
            row_model.model_validate(row_dict)
        except ValidationError as exc:
            row_errors.append((index, str(exc)))

    if row_errors:
        raise SchemaValidationError(dataset_name, row_errors)
