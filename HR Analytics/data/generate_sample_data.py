"""Generates a synthetic (fully fake) HR attrition dataset for demo/testing purposes.

Run directly: python data/generate_sample_data.py
Produces sample_hr_data.csv and sample_hr_data.xlsx alongside this script.
No real employee data is used anywhere in this file.
"""
from pathlib import Path

import numpy as np
import pandas as pd

OUTPUT_DIR = Path(__file__).resolve().parent

DEPARTMENTS = ["Sales", "Research & Development", "Human Resources", "Engineering", "Finance"]
JOB_ROLES = [
    "Sales Executive", "Research Scientist", "HR Specialist", "Software Engineer",
    "Financial Analyst", "Manager", "Lab Technician", "Recruiter",
]
EDUCATION_FIELDS = ["Life Sciences", "Marketing", "Technical Degree", "Human Resources", "Other"]
MARITAL_STATUS = ["Single", "Married", "Divorced"]


def generate_sample_dataframe(n_rows: int = 300, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)

    age = rng.integers(21, 60, size=n_rows)
    years_at_company = np.clip((age - 21) * rng.uniform(0.05, 0.5, size=n_rows), 0, 37).round().astype(int)
    monthly_income = (rng.normal(6500, 2800, size=n_rows).clip(1500, 20000)).round(0).astype(int)
    job_satisfaction = rng.integers(1, 5, size=n_rows)
    environment_satisfaction = rng.integers(1, 5, size=n_rows)
    work_life_balance = rng.integers(1, 5, size=n_rows)
    performance_rating = rng.integers(1, 4, size=n_rows)
    distance_from_home = rng.integers(1, 30, size=n_rows)
    training_times_last_year = rng.integers(0, 6, size=n_rows)
    overtime = rng.choice(["Yes", "No"], size=n_rows, p=[0.3, 0.7])
    department = rng.choice(DEPARTMENTS, size=n_rows)
    job_role = rng.choice(JOB_ROLES, size=n_rows)
    education_field = rng.choice(EDUCATION_FIELDS, size=n_rows)
    marital_status = rng.choice(MARITAL_STATUS, size=n_rows)
    gender = rng.choice(["Male", "Female"], size=n_rows)

    attrition_score = (
        (job_satisfaction <= 2).astype(float) * 0.25
        + (work_life_balance <= 2).astype(float) * 0.2
        + (overtime == "Yes").astype(float) * 0.2
        + (years_at_company <= 2).astype(float) * 0.15
        + (monthly_income < 4000).astype(float) * 0.2
        + rng.uniform(0, 0.3, size=n_rows)
    )
    attrition = np.where(attrition_score > 0.55, "Yes", "No")

    df = pd.DataFrame({
        "EmployeeID": [f"E{1000 + i}" for i in range(n_rows)],
        "Age": age,
        "Gender": gender,
        "Department": department,
        "JobRole": job_role,
        "EducationField": education_field,
        "MaritalStatus": marital_status,
        "MonthlyIncome": monthly_income,
        "YearsAtCompany": years_at_company,
        "DistanceFromHome": distance_from_home,
        "JobSatisfaction": job_satisfaction,
        "EnvironmentSatisfaction": environment_satisfaction,
        "WorkLifeBalance": work_life_balance,
        "PerformanceRating": performance_rating,
        "TrainingTimesLastYear": training_times_last_year,
        "OverTime": overtime,
        "Attrition": attrition,
    })

    # Sprinkle a few realistic missing values to exercise data-quality handling.
    missing_idx = rng.choice(n_rows, size=max(1, n_rows // 40), replace=False)
    df.loc[missing_idx, "MonthlyIncome"] = np.nan

    return df


if __name__ == "__main__":
    frame = generate_sample_dataframe()
    frame.to_csv(OUTPUT_DIR / "sample_hr_data.csv", index=False)
    frame.to_excel(OUTPUT_DIR / "sample_hr_data.xlsx", index=False)
    print(f"Wrote {len(frame)} rows to {OUTPUT_DIR}")
