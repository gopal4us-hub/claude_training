"""Escape spreadsheet-formula-injection payloads on export (CLAUDE.md section 10)."""

_TRIGGER_CHARS = ("=", "+", "-", "@")


def escape_cell(value):
    """Prefix a leading apostrophe if a user-controlled string could be interpreted
    as a spreadsheet formula by a downstream application (Excel/Sheets/LibreOffice)."""
    if isinstance(value, str) and value.startswith(_TRIGGER_CHARS):
        return "'" + value
    return value
