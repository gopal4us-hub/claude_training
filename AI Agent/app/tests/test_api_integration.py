"""End-to-end API tests for upload -> analysis -> question -> export.

APP_DATA_DIR must be pointed at an isolated temp directory *before* app.db.session
(and anything importing it) is loaded for the first time, since it reads the env
var at module import time to build the SQLite URL.
"""
from __future__ import annotations

import os
import tempfile

os.environ["APP_DATA_DIR"] = tempfile.mkdtemp(prefix="fin_agent_test_")

from fastapi.testclient import TestClient

from app.api.main import app
from app.db.session import init_db

init_db()
client = TestClient(app)
HEADERS = {"X-Session-Id": "test-session-1"}

CSV_CONTENT = (
    "Entity,Statement,Account,Period,Scenario,Currency,Unit,Amount\n"
    "Acme,income_statement,Total Revenue,2025-Q1,actual,USD,1,1000000\n"
    "Acme,income_statement,Cost of Sales,2025-Q1,actual,USD,1,600000\n"
    "Acme,income_statement,Gross Profit,2025-Q1,actual,USD,1,400000\n"
)


def _select_governance_profile():
    resp = client.post("/api/governance/profile", headers=HEADERS, json={"profile_key": "us-default"})
    assert resp.status_code == 200, resp.text


def _upload_sample_csv():
    resp = client.post(
        "/api/files",
        headers=HEADERS,
        files=[("files", ("data.csv", CSV_CONTENT.encode(), "text/csv"))],
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_health_endpoints():
    assert client.get("/health/live").status_code == 200
    assert client.get("/health/ready").status_code == 200


def test_analysis_blocked_without_governance_profile():
    resp = client.post(
        "/api/files",
        headers={"X-Session-Id": "no-profile-session"},
        files=[("files", ("data.csv", CSV_CONTENT.encode(), "text/csv"))],
    )
    assert resp.status_code == 428


def test_full_upload_analysis_question_export_flow():
    _select_governance_profile()

    files_status = _upload_sample_csv()
    assert len(files_status) == 1
    assert files_status[0]["status"] == "ready"
    assert files_status[0]["status_reasons"] == []

    analysis_resp = client.post(
        "/api/analysis", headers=HEADERS, json={"period": "2025-Q1"}
    )
    assert analysis_resp.status_code == 200, analysis_resp.text
    analysis = analysis_resp.json()
    assert analysis["period"] == "2025-Q1"

    gross_margin = next(k for k in analysis["kpis"] if k["key"] == "gross_margin")
    assert gross_margin["status"] == "computed"
    assert gross_margin["value"] == "0.4000"

    gross_profit_check = next(c for c in analysis["reconciliation"] if c["name"] == "gross_profit_identity")
    assert gross_profit_check["status"] == "passed"

    results_resp = client.get(f"/api/results/{analysis['id']}", headers=HEADERS)
    assert results_resp.status_code == 200
    assert results_resp.json()["id"] == analysis["id"]

    answered = client.post(
        "/api/questions", headers=HEADERS, json={"question": "What was revenue in 2025-Q1?"}
    )
    assert answered.status_code == 200
    answer_body = answered.json()
    assert answer_body["status"] == "answered"
    assert "1000000" in answer_body["answer_text"]
    assert answer_body["citations"]
    assert answer_body["verified"] is True

    abstained = client.post(
        "/api/questions", headers=HEADERS, json={"question": "What was net income in 2025-Q1?"}
    )
    assert abstained.status_code == 200
    abstained_body = abstained.json()
    assert abstained_body["status"] == "abstained"
    assert abstained_body["missing"]

    export_blocked = client.post(
        "/api/exports", headers=HEADERS, json={"analysis_id": analysis["id"], "human_reviewed": False}
    )
    assert export_blocked.status_code == 428

    export_ok = client.post(
        "/api/exports", headers=HEADERS, json={"analysis_id": analysis["id"], "human_reviewed": True}
    )
    assert export_ok.status_code == 200, export_ok.text
    export_body = export_ok.json()
    assert export_body["filename"].endswith(".xlsx")

    download = client.get(export_body["download_url"])
    assert download.status_code == 200
    assert download.headers["content-type"].startswith("application/vnd.openxmlformats")

    audit_resp = client.get("/api/audit", headers=HEADERS)
    assert audit_resp.status_code == 200
    actions = {e["action"] for e in audit_resp.json()}
    assert {"file_uploaded", "analysis_run", "question_answered", "export_created"} <= actions
