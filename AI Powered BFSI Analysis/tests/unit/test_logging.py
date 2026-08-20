"""Unit tests for src.common.logging - the JSON formatter and logger factory.

CLAUDE.md S8 forbids logging raw PII; callers are only supposed to pass
identifiers via ``extra``. These tests verify the formatter's shape/merge
behaviour and the no-duplicate-handler guard, not a PII-scanning behaviour
(there is none to test - the module trusts callers per its own docstring).
"""

from __future__ import annotations

import json
import logging

from src.common.logging import JsonFormatter, get_logger


def _make_record(message: str = "hello", **extra: object) -> logging.LogRecord:
    record = logging.LogRecord(
        name="test.logger",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg=message,
        args=None,
        exc_info=None,
    )
    for key, value in extra.items():
        setattr(record, key, value)
    return record


class TestJsonFormatter:
    def test_format_produces_valid_json_with_required_keys(self) -> None:
        formatter = JsonFormatter()
        payload = json.loads(formatter.format(_make_record("hello")))
        assert payload["level"] == "INFO"
        assert payload["logger"] == "test.logger"
        assert payload["message"] == "hello"
        assert "timestamp" in payload

    def test_extra_fields_are_merged_into_the_payload(self) -> None:
        formatter = JsonFormatter()
        payload = json.loads(
            formatter.format(_make_record("hello", transaction_id="T1", rule_id="RULE-A"))
        )
        assert payload["transaction_id"] == "T1"
        assert payload["rule_id"] == "RULE-A"

    def test_reserved_record_attributes_are_not_treated_as_extras(self) -> None:
        formatter = JsonFormatter()
        payload = json.loads(formatter.format(_make_record("hello")))
        # pathname/lineno/args etc. are LogRecord internals, not caller-supplied
        # extras, and must not appear in the JSON payload.
        assert "pathname" not in payload
        assert "lineno" not in payload
        assert "args" not in payload


class TestGetLogger:
    def test_returns_a_logger_with_one_handler(self) -> None:
        logger = get_logger("test.get_logger.single")
        assert len(logger.handlers) == 1
        assert isinstance(logger.handlers[0].formatter, JsonFormatter)

    def test_calling_twice_does_not_attach_a_duplicate_handler(self) -> None:
        get_logger("test.get_logger.repeat")
        logger = get_logger("test.get_logger.repeat")
        assert len(logger.handlers) == 1

    def test_does_not_propagate_to_the_root_logger(self) -> None:
        logger = get_logger("test.get_logger.propagate")
        assert logger.propagate is False
