"""Unit tests for src.ingestion.schemas.validate_dataframe and
SchemaValidationError - the missing-column path, the multi-row-error
collection, and the >20-row truncation message that no existing dataset
fixture happens to trigger.
"""

from __future__ import annotations

import pandas as pd
import pytest

from src.ingestion.schemas import CustomerRow, SchemaValidationError, validate_dataframe


class TestValidateDataframe:
    def test_missing_required_column_raises_immediately(self) -> None:
        frame = pd.DataFrame({"customer_id": ["C1"], "kyc_status": ["VERIFIED"]})
        with pytest.raises(SchemaValidationError) as exc_info:
            validate_dataframe(frame, CustomerRow, dataset_name="customers")
        assert "risk_category" in str(exc_info.value)

    def test_multiple_bad_rows_are_all_collected_not_just_the_first(self) -> None:
        frame = pd.DataFrame(
            {
                "customer_id": ["C1", "C2", "C3"],
                "kyc_status": ["VERIFIED", None, "PENDING"],
                "risk_category": [None, "LOW", "LOW"],
            }
        )
        with pytest.raises(SchemaValidationError) as exc_info:
            validate_dataframe(frame, CustomerRow, dataset_name="customers")
        assert len(exc_info.value.row_errors) == 2

    def test_clean_dataframe_does_not_raise(self) -> None:
        frame = pd.DataFrame(
            {
                "customer_id": ["C1"],
                "kyc_status": ["VERIFIED"],
                "risk_category": ["LOW"],
            }
        )
        validate_dataframe(frame, CustomerRow, dataset_name="customers")


class TestSchemaValidationErrorMessage:
    def test_truncates_at_twenty_rows_with_a_count_suffix(self) -> None:
        row_errors = [(i, f"error {i}") for i in range(25)]
        error = SchemaValidationError("customers", row_errors)
        message = str(error)
        assert "row 19" in message
        assert "row 20" not in message
        assert "... and 5 more" in message

    def test_no_suffix_when_at_or_under_twenty_rows(self) -> None:
        row_errors = [(i, f"error {i}") for i in range(20)]
        error = SchemaValidationError("customers", row_errors)
        assert "more" not in str(error)
