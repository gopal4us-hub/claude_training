"""Environment/configuration loading. No secrets are ever hard-coded here."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"
AUDIT_LOG_PATH = LOGS_DIR / "audit.log"

SAMPLE_CSV_PATH = DATA_DIR / "sample_hr_data.csv"
SAMPLE_XLSX_PATH = DATA_DIR / "sample_hr_data.xlsx"

ANTHROPIC_API_KEY: str | None = os.environ.get("ANTHROPIC_API_KEY") or None
LLM_MODEL: str = os.environ.get("LLM_MODEL", "claude-sonnet-5")

ALLOWED_FILE_EXTENSIONS = (".csv", ".xlsx", ".xls")
LARGE_DATASET_ROW_THRESHOLD = 50_000
MAX_UPLOAD_ROWS_HARD_LIMIT = 500_000

IDENTIFIER_COLUMNS = ("employeeid", "employee_id", "name", "fullname", "full_name", "email")

ROLES = ("Viewer", "HR Manager", "Admin")

LOGS_DIR.mkdir(parents=True, exist_ok=True)


def has_llm_access() -> bool:
    """Whether the LLM/chatbot layer can be used this session."""
    return bool(ANTHROPIC_API_KEY)
