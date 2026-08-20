from modules import governance


def test_mask_identifiers_removes_employee_id_for_non_admin(sample_df):
    masked = governance.mask_identifiers(sample_df, role="Viewer")
    assert "EmployeeID" not in masked.columns


def test_mask_identifiers_keeps_employee_id_for_admin(sample_df):
    unmasked = governance.mask_identifiers(sample_df, role="Admin")
    assert "EmployeeID" in unmasked.columns


def test_can_view_raw_table_role_gating():
    assert not governance.can_view_raw_table("Viewer")
    assert governance.can_view_raw_table("HR Manager")
    assert governance.can_view_raw_table("Admin")


def test_validate_role_falls_back_to_default_for_unknown_role():
    assert governance.validate_role("SuperUser") == "Viewer"
    assert governance.validate_role("Admin") == "Admin"


def test_audit_log_writes_and_reads_entries(tmp_path, monkeypatch):
    log_path = tmp_path / "audit.log"
    monkeypatch.setattr(governance, "AUDIT_LOG_PATH", log_path)

    governance.audit_log("test_event", "Viewer", "some detail")

    entries = governance.read_audit_log()
    assert len(entries) == 1
    assert "test_event" in entries[0]
    assert "Viewer" in entries[0]
