"""Validates uploaded HR datasets before they reach the analytics engine.

Covers: incorrect file format, empty dataset, missing values, and large datasets.
Never raises on recoverable issues -- returns a ValidationResult the UI can render.
"""
from dataclasses import dataclass, field
from io import BytesIO
from pathlib import Path

import pandas as pd

from config import ALLOWED_FILE_EXTENSIONS, LARGE_DATASET_ROW_THRESHOLD, MAX_UPLOAD_ROWS_HARD_LIMIT


@dataclass
class ValidationResult:
    is_valid: bool
    dataframe: pd.DataFrame | None = None
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _read_dataframe(file_name: str, file_bytes: bytes) -> pd.DataFrame:
    suffix = Path(file_name).suffix.lower()
    buffer = BytesIO(file_bytes)
    if suffix == ".csv":
        return pd.read_csv(buffer)
    return pd.read_excel(buffer)


def validate_uploaded_file(file_name: str, file_bytes: bytes) -> ValidationResult:
    """Validate an uploaded CSV/Excel file and return a parsed dataframe if valid."""
    errors: list[str] = []
    warnings: list[str] = []

    suffix = Path(file_name).suffix.lower()
    if suffix not in ALLOWED_FILE_EXTENSIONS:
        errors.append(
            f"Unsupported file type '{suffix or 'unknown'}'. "
            f"Please upload one of: {', '.join(ALLOWED_FILE_EXTENSIONS)}."
        )
        return ValidationResult(is_valid=False, errors=errors)

    if not file_bytes:
        errors.append("The uploaded file is empty (0 bytes).")
        return ValidationResult(is_valid=False, errors=errors)

    try:
        df = _read_dataframe(file_name, file_bytes)
    except Exception as exc:  # malformed/corrupt file, wrong-format content, etc.
        errors.append(f"Could not parse the file as {suffix}: {exc}")
        return ValidationResult(is_valid=False, errors=errors)

    if df.empty or df.shape[1] == 0:
        errors.append("The dataset has no rows/columns after parsing. Please upload a non-empty dataset.")
        return ValidationResult(is_valid=False, errors=errors)

    if len(df) > MAX_UPLOAD_ROWS_HARD_LIMIT:
        errors.append(
            f"Dataset has {len(df):,} rows, which exceeds the hard limit of "
            f"{MAX_UPLOAD_ROWS_HARD_LIMIT:,} rows. Please upload a smaller extract."
        )
        return ValidationResult(is_valid=False, errors=errors)

    if len(df) > LARGE_DATASET_ROW_THRESHOLD:
        warnings.append(
            f"Dataset has {len(df):,} rows. This is a large dataset -- charts and KPIs "
            "will be computed on the full data but may take a moment to render."
        )

    missing_summary = df.isna().sum()
    missing_cols = missing_summary[missing_summary > 0]
    if not missing_cols.empty:
        details = ", ".join(f"{col} ({count})" for col, count in missing_cols.items())
        warnings.append(f"Missing values detected in: {details}. Rows are kept; affected metrics use available data only.")

    df.columns = [str(c).strip() for c in df.columns]

    return ValidationResult(is_valid=True, dataframe=df, errors=errors, warnings=warnings)
