import sys
from io import BytesIO
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@pytest.fixture
def sample_df() -> pd.DataFrame:
    return pd.DataFrame({
        "EmployeeID": ["E1000", "E1001", "E1002", "E1003", "E1004", "E1005"],
        "Department": ["Sales", "Sales", "Engineering", "Engineering", "HR", "HR"],
        "Attrition": ["Yes", "No", "Yes", "No", "No", "Yes"],
        "MonthlyIncome": [4000, 6000, 8000, 9000, 5000, 4500],
        "YearsAtCompany": [1, 5, 2, 8, 3, 1],
        "JobSatisfaction": [2, 4, 1, 4, 3, 2],
    })


def to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")


def to_xlsx_bytes(df: pd.DataFrame) -> bytes:
    buffer = BytesIO()
    df.to_excel(buffer, index=False)
    return buffer.getvalue()
