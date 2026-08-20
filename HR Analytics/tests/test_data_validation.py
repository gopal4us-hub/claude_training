import pandas as pd

from modules.data_validation import validate_uploaded_file
from tests.conftest import to_csv_bytes, to_xlsx_bytes


def test_valid_csv_upload(sample_df):
    result = validate_uploaded_file("employees.csv", to_csv_bytes(sample_df))
    assert result.is_valid
    assert len(result.dataframe) == len(sample_df)


def test_valid_excel_upload(sample_df):
    result = validate_uploaded_file("employees.xlsx", to_xlsx_bytes(sample_df))
    assert result.is_valid
    assert len(result.dataframe) == len(sample_df)


def test_missing_value_dataset_is_valid_with_warning(sample_df):
    df_with_gaps = sample_df.copy()
    df_with_gaps.loc[0, "MonthlyIncome"] = None
    result = validate_uploaded_file("employees.csv", to_csv_bytes(df_with_gaps))
    assert result.is_valid
    assert any("Missing values" in w for w in result.warnings)


def test_incorrect_file_format_is_rejected():
    result = validate_uploaded_file("employees.txt", b"not,a,real,csv,file")
    assert not result.is_valid
    assert result.errors


def test_malformed_excel_content_is_rejected():
    result = validate_uploaded_file("employees.xlsx", b"this is not a real xlsx file")
    assert not result.is_valid
    assert result.errors


def test_empty_dataset_is_rejected():
    result = validate_uploaded_file("employees.csv", b"")
    assert not result.is_valid
    assert "empty" in result.errors[0].lower()


def test_empty_dataframe_after_parsing_is_rejected():
    empty_df = pd.DataFrame(columns=["Department", "Attrition"])
    result = validate_uploaded_file("employees.csv", to_csv_bytes(empty_df))
    assert not result.is_valid


def test_large_dataset_warns_but_is_valid():
    from config import LARGE_DATASET_ROW_THRESHOLD

    large_df = pd.DataFrame({
        "Department": ["Sales"] * (LARGE_DATASET_ROW_THRESHOLD + 1),
        "Attrition": ["No"] * (LARGE_DATASET_ROW_THRESHOLD + 1),
    })
    result = validate_uploaded_file("employees.csv", to_csv_bytes(large_df))
    assert result.is_valid
    assert any("large dataset" in w.lower() for w in result.warnings)
