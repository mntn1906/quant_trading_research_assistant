"""Validation for structured tool calls."""

from __future__ import annotations

import math
from datetime import date
from typing import Any


ALLOWED_TOOLS = {
    "market_data_search",
    "technical_indicator_calculator",
    "financial_news_search",
    "risk_analysis_calculator",
}

SCHEMAS = {
    "market_data_search": {
        "required": ["symbol", "start_date", "end_date", "interval"],
        "types": {"symbol": str, "start_date": str, "end_date": str, "interval": str},
    },
    "technical_indicator_calculator": {
        "required": ["ohlcv", "indicator", "period"],
        "types": {"ohlcv": list, "indicator": str, "period": int},
    },
    "financial_news_search": {
        "required": ["query"],
        "types": {"query": str},
    },
    "risk_analysis_calculator": {
        "required": ["entry_price", "stop_loss", "target_price", "maximum_cash_risk"],
        "types": {
            "entry_price": (int, float),
            "stop_loss": (int, float),
            "target_price": (int, float),
            "maximum_cash_risk": (int, float),
        },
    },
}


class SchemaValidationError(ValueError):
    """Raised when a tool call violates the approved schema."""


def validate_iso_date(value: str, name: str) -> None:
    try:
        date.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        raise SchemaValidationError(f"{name} must be a valid YYYY-MM-DD date") from exc


def validate_tool_call(tool_name: str, parameters: dict[str, Any]) -> dict[str, Any]:
    """Validate and return a normalized tool call; never mutate or silently correct inputs."""
    if not isinstance(tool_name, str) or tool_name not in ALLOWED_TOOLS:
        raise SchemaValidationError("Unknown or unauthorized tool name")
    if not isinstance(parameters, dict):
        raise SchemaValidationError("parameters must be a JSON object")

    schema = SCHEMAS[tool_name]
    missing = [key for key in schema["required"] if key not in parameters]
    if missing:
        raise SchemaValidationError("Missing required parameters: " + ", ".join(missing))

    unexpected = set(parameters) - set(schema["types"])
    if unexpected:
        raise SchemaValidationError("Unexpected parameters: " + ", ".join(sorted(unexpected)))

    for key, expected in schema["types"].items():
        if key not in parameters:
            continue
        value = parameters[key]
        if not isinstance(value, expected):
            raise SchemaValidationError(f"{key} has invalid data type")

    if tool_name == "market_data_search":
        if not parameters["symbol"].strip():
            raise SchemaValidationError("symbol must not be empty")
        validate_iso_date(parameters["start_date"], "start_date")
        validate_iso_date(parameters["end_date"], "end_date")
        if parameters["start_date"] > parameters["end_date"]:
            raise SchemaValidationError("start_date must not be after end_date")
        if parameters["interval"] not in {"1d", "1h", "5m", "1m"}:
            raise SchemaValidationError("interval must be one of: 1d, 1h, 5m, 1m")

    if tool_name == "technical_indicator_calculator":
        indicator = parameters["indicator"].upper()
        if indicator not in {"SMA", "EMA", "RSI", "VOLATILITY"}:
            raise SchemaValidationError("indicator must be SMA, EMA, RSI or VOLATILITY")
        parameters["indicator"] = indicator
        period = parameters["period"]
        if isinstance(period, bool) or not isinstance(period, int) or period < 2:
            raise SchemaValidationError("period must be an integer of at least 2")

    if tool_name == "financial_news_search":
        if not parameters["query"].strip():
            raise SchemaValidationError("query must not be empty")
        if len(parameters["query"]) > 200:
            raise SchemaValidationError("query must be at most 200 characters")

    if tool_name == "risk_analysis_calculator":
        for key, value in parameters.items():
            if isinstance(value, bool) or not math.isfinite(float(value)):
                raise SchemaValidationError(f"{key} must be a finite number")
            if float(value) <= 0:
                raise SchemaValidationError(f"{key} must be greater than zero")

    return {
        "tool_name": tool_name,
        "parameters": parameters,
        "status": "READY",
        "result": None,
        "error": None,
    }
