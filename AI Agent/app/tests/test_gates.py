from app.agents.gates import export_gate, extraction_gate, integrity_gate, upload_gate
from app.finance.reconciliation import ReconciliationCheck
from app.parsers.common import ParseResult, RawRow


def test_upload_gate_blocks_disallowed_extension():
    result = upload_gate("malware.exe", "exe", b"MZ\x90\x00", 0, 0)
    assert result.status == "blocked"


def test_upload_gate_blocks_bad_signature():
    result = upload_gate("fake.pdf", "pdf", b"not a real pdf", 0, 0)
    assert result.status == "blocked"


def test_upload_gate_passes_valid_csv():
    result = upload_gate("data.csv", "csv", b"Entity,Statement\nAcme,income_statement\n", 0, 0)
    assert result.status == "passed"


def test_extraction_gate_blocks_on_errors():
    result = extraction_gate(ParseResult(rows=[], errors=["could not open file"]))
    assert result.status == "blocked"


def test_extraction_gate_blocks_on_no_rows():
    result = extraction_gate(ParseResult(rows=[]))
    assert result.status == "blocked"


def test_extraction_gate_warns_on_row_warnings():
    row = RawRow(
        entity="Acme", statement_type="income_statement", account_label="Revenue", period="2025-Q1",
        scenario="actual", currency="USD", unit="1", amount=None, sheet_or_page="S1", cell_or_row="A1",
        warnings=["amount cell is empty"],
    )
    result = extraction_gate(ParseResult(rows=[row], extraction_quality="medium"))
    assert result.status == "warning"


def test_integrity_gate_blocked_when_any_check_blocked():
    checks = [ReconciliationCheck(name="balance_sheet_identity", status="blocked", detail="off by 500")]
    result = integrity_gate(checks)
    assert result.status == "blocked"


def test_integrity_gate_passed_when_all_pass_or_na():
    checks = [ReconciliationCheck(name="x", status="passed", detail=""), ReconciliationCheck(name="y", status="not_applicable", detail="")]
    result = integrity_gate(checks)
    assert result.status == "passed"


def test_export_gate_requires_human_review():
    assert export_gate(False).status == "blocked"
    assert export_gate(True).status == "passed"
