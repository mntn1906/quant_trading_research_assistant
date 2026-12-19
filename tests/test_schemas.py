import pytest

from schemas import SchemaValidationError, validate_tool_call


def test_valid_market_call():
    call = validate_tool_call(
        "market_data_search",
        {"symbol": "TCS", "start_date": "2025-01-01",
         "end_date": "2025-01-31", "interval": "1d"},
    )
    assert call["status"] == "READY"


def test_missing_parameter():
    with pytest.raises(SchemaValidationError, match="Missing required"):
        validate_tool_call("market_data_search", {"symbol": "TCS"})


def test_unknown_tool():
    with pytest.raises(SchemaValidationError):
        validate_tool_call("__import__", {})


def test_invalid_date_and_range():
    with pytest.raises(SchemaValidationError):
        validate_tool_call(
            "market_data_search",
            {"symbol": "TCS", "start_date": "bad", "end_date": "2025-01-31", "interval": "1d"},
        )
