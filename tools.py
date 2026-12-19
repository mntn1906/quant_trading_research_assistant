"""Centralized, allow-listed tool execution engine."""

from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Callable

from data_provider import market_data_search
from indicators import technical_indicator_calculator
from news import financial_news_search
from risk import risk_analysis_calculator
from schemas import SchemaValidationError, validate_tool_call


ALLOWED_TOOLS = [
    "market_data_search",
    "technical_indicator_calculator",
    "financial_news_search",
    "risk_analysis_calculator",
]

TOOL_REGISTRY: dict[str, Callable] = {
    "market_data_search": market_data_search,
    "technical_indicator_calculator": technical_indicator_calculator,
    "financial_news_search": financial_news_search,
    "risk_analysis_calculator": risk_analysis_calculator,
}

RECOVERABLE_ERRORS = {"RATE_LIMIT_ERROR", "TRANSIENT_ERROR", "SERVICE_ERROR"}


def _categorize_error(error: BaseException) -> tuple[str, str]:
    message = str(error)
    if "RATE_LIMIT_ERROR" in message:
        return "RATE_LIMIT_ERROR", message
    if "AUTHORIZATION_ERROR" in message or isinstance(error, PermissionError):
        return "AUTHORIZATION_ERROR", message
    if "TRANSIENT_ERROR" in message:
        return "TRANSIENT_ERROR", message
    if "DATA_ERROR" in message:
        return "DATA_ERROR", message
    if "SERVICE_ERROR" in message:
        return "SERVICE_ERROR", message
    if isinstance(error, (SchemaValidationError, ValueError, TypeError)):
        return "INPUT_ERROR", message
    return "UNKNOWN_ERROR", message


def _validate_result(tool_name: str, result: object) -> None:
    if not isinstance(result, dict):
        raise ValueError("DATA_ERROR: Tool result must be a dictionary")
    if tool_name == "market_data_search":
        if not isinstance(result.get("data"), list) or not result["data"]:
            raise ValueError("DATA_ERROR: Market-data result is empty")
    if tool_name == "technical_indicator_calculator":
        if "latest" not in result or "values" not in result:
            raise ValueError("DATA_ERROR: Indicator result is malformed")
    if tool_name == "financial_news_search":
        if not isinstance(result.get("articles"), list):
            raise ValueError("DATA_ERROR: News result is malformed")
    if tool_name == "risk_analysis_calculator":
        required = {
            "risk_per_unit", "potential_reward_per_unit", "risk_to_reward_ratio",
            "maximum_position_quantity", "total_planned_cash_risk",
        }
        if not required.issubset(result):
            raise ValueError("DATA_ERROR: Risk result is malformed")


def execute_tool(tool_name: str, parameters: dict,
                 authorized: bool = True) -> dict:
    """Execute only approved tools after strict schema and authorization checks."""
    started = time.monotonic()
    retries = 0
    try:
        if tool_name not in ALLOWED_TOOLS:
            return {
                "tool_name": tool_name,
                "parameters": parameters,
                "status": "REJECTED",
                "result": None,
                "error": {"category": "AUTHORIZATION_ERROR", "message": "Unknown or unauthorized tool name"},
                "authorization": "DENIED",
                "retries": 0,
                "duration_seconds": time.monotonic() - started,
            }
        if not authorized:
            return {
                "tool_name": tool_name,
                "parameters": parameters,
                "status": "REJECTED",
                "result": None,
                "error": {"category": "AUTHORIZATION_ERROR", "message": "Tool execution is not authorized"},
                "authorization": "DENIED",
                "retries": 0,
                "duration_seconds": time.monotonic() - started,
            }
        if not isinstance(parameters, dict):
            return {
                "tool_name": tool_name,
                "parameters": parameters,
                "status": "REJECTED",
                "result": None,
                "error": {"category": "INPUT_ERROR", "message": "parameters must be a JSON object"},
                "authorization": "ALLOWED",
                "retries": 0,
                "duration_seconds": time.monotonic() - started,
            }

        try:
            call = validate_tool_call(tool_name, dict(parameters))
        except SchemaValidationError as exc:
            return {
                "tool_name": tool_name,
                "parameters": parameters,
                "status": "REJECTED",
                "result": None,
                "error": {"category": "INPUT_ERROR", "message": str(exc)},
                "authorization": "ALLOWED",
                "retries": 0,
                "duration_seconds": time.monotonic() - started,
            }

        function = TOOL_REGISTRY[tool_name]
        while True:
            try:
                result = function(**call["parameters"])
                _validate_result(tool_name, result)
                return {
                    "tool_name": tool_name,
                    "parameters": call["parameters"],
                    "status": "SUCCESS",
                    "result": result,
                    "error": None,
                    "authorization": "ALLOWED",
                    "retries": retries,
                    "duration_seconds": time.monotonic() - started,
                }
            except Exception as exc:
                category, message = _categorize_error(exc)
                if category not in RECOVERABLE_ERRORS or retries >= 2:
                    return {
                        "tool_name": tool_name,
                        "parameters": call["parameters"],
                        "status": "FAILED",
                        "result": None,
                        "error": {"category": category, "message": message},
                        "authorization": "ALLOWED",
                        "retries": retries,
                        "duration_seconds": time.monotonic() - started,
                    }
                retries += 1
                time.sleep(0.05 * (2 ** (retries - 1)))
    except Exception as exc:
        category, message = _categorize_error(exc)
        return {
            "tool_name": tool_name,
            "parameters": parameters,
            "status": "FAILED",
            "result": None,
            "error": {"category": category, "message": message},
            "authorization": "ALLOWED",
            "retries": retries,
            "duration_seconds": time.monotonic() - started,
        }
