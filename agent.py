"""Rule-based natural-language intent detection and parameter extraction."""

from __future__ import annotations

import re
from datetime import date, timedelta

from logger import log_interaction
from tools import execute_tool


KNOWN_SYMBOLS = (
    "RELIANCE", "TCS", "INFY", "NIFTY", "SENSEX", "NVDA", "NVIDIA",
    "AAPL", "MSFT", "GOOG", "GOOGL", "AMZN", "TSLA",
)


def detect_intent(query: str) -> str:
    text = query.lower()
    if any(word in text for word in ("news", "headline", "financial news")):
        return "FINANCIAL_NEWS"
    if any(word in text for word in (
        "risk-to-reward", "risk to reward", "position size", "maximum risk",
        "stop-loss", "stop loss", "target price", "entry price",
    )):
        return "RISK_ANALYSIS"
    if any(word in text for word in (
        "rsi", "moving average", "sma", "ema", "volatility", "indicator",
    )):
        return "TECHNICAL_INDICATOR"
    if any(word in text for word in (
        "fundamental", "fundamentals", "pe ratio", "earnings", "balance sheet",
    )):
        return "COMPANY_FUNDAMENTALS"
    if any(word in text for word in (
        "historical", "ohlcv", "market data", "candlestick", "price history",
    )):
        return "MARKET_DATA"
    if any(word in text for word in ("compare", "stocks", "stock")):
        return "MARKET_DATA"
    return "UNKNOWN"


def extract_symbol(query: str) -> str | None:
    upper = query.upper()
    for symbol in KNOWN_SYMBOLS:
        if re.search(rf"\b{re.escape(symbol)}\b", upper):
            return "NVDA" if symbol == "NVIDIA" else symbol
    match = re.search(r"\b([A-Z][A-Z0-9]{1,9})\b", query)
    return match.group(1) if match else None


def extract_period(query: str) -> int | None:
    match = re.search(r"\b(\d{1,3})[\s-]*(?:day|period)", query.lower())
    return int(match.group(1)) if match else None


def extract_indicator(query: str) -> str | None:
    text = query.lower()
    if "rsi" in text:
        return "RSI"
    if "moving average" in text or "sma" in text:
        return "SMA"
    if "ema" in text:
        return "EMA"
    if "volatility" in text:
        return "VOLATILITY"
    return None


def extract_numbers(query: str) -> list[float]:
    return [float(value.replace(",", "")) for value in re.findall(r"(?<![\w.])\d+(?:,\d{3})*(?:\.\d+)?", query)]


def process_query(query: str) -> dict:
    intent = detect_intent(query)
    clarification = None
    tool_name = None
    parameters: dict = {}

    if intent == "FINANCIAL_NEWS":
        tool_name = "financial_news_search"
        symbol = extract_symbol(query)
        parameters = {"query": symbol or query}
        if not symbol and len(query.strip()) < 3:
            clarification = "Please provide a company name or symbol to search."

    elif intent == "MARKET_DATA" or intent == "COMPANY_FUNDAMENTALS":
        tool_name = "market_data_search"
        symbol = extract_symbol(query)
        if symbol:
            end = date.today()
            parameters = {
                "symbol": symbol,
                "start_date": (end - timedelta(days=365)).isoformat(),
                "end_date": end.isoformat(),
                "interval": "1d",
            }
        else:
            clarification = "Please provide a stock symbol."

    elif intent == "TECHNICAL_INDICATOR":
        tool_name = "technical_indicator_calculator"
        symbol = extract_symbol(query)
        indicator = extract_indicator(query)
        period = extract_period(query)
        if not symbol:
            clarification = "Please provide a stock symbol."
        elif not indicator:
            clarification = "Please specify an indicator: SMA, EMA, RSI or VOLATILITY."
        elif not period:
            clarification = "Please specify the indicator period."
        else:
            from data_provider import market_data_search
            end = date.today()
            market = market_data_search(
                symbol, (end - timedelta(days=365)).isoformat(),
                end.isoformat(), "1d",
            )
            parameters = {"ohlcv": market["data"], "indicator": indicator, "period": period}

    elif intent == "RISK_ANALYSIS":
        tool_name = "risk_analysis_calculator"
        numbers = extract_numbers(query)
        position_keys = re.findall(r"(entry|stop[- ]?loss|target|maximum risk)", query.lower())
        # Natural-language risk queries require explicit values; do not guess missing values.
        if len(numbers) >= 4:
            parameters = {
                "entry_price": numbers[0],
                "stop_loss": numbers[1],
                "target_price": numbers[2],
                "maximum_cash_risk": numbers[3],
            }
        else:
            clarification = "Please provide entry price, stop-loss, target price, and maximum cash risk."
    else:
        clarification = "I could not determine the intent. Try a market-data, indicator, news, or risk query."

    if clarification:
        response = {
            "intent": intent,
            "tool": tool_name,
            "parameters": parameters,
            "clarification": clarification,
            "tool_call": None,
        }
        log_interaction(query, intent, tool_name or "", parameters, "NOT_EXECUTED",
                        "none", "CLARIFICATION_REQUIRED", 0, "INPUT_ERROR", 0)
        return response

    tool_response = execute_tool(tool_name, parameters)
    provider = "none"
    if tool_response["status"] == "SUCCESS" and isinstance(tool_response["result"], dict):
        provider = str(tool_response["result"].get("provider") or
                       tool_response["result"].get("source") or "calculator")
    log_interaction(
        query, intent, tool_name, parameters,
        tool_response["authorization"], provider,
        tool_response["status"], tool_response["retries"],
        tool_response["error"]["category"] if tool_response["error"] else None,
        tool_response["duration_seconds"],
        str(tool_response["result"].get("retrieval_timestamp"))
        if tool_response["status"] == "SUCCESS" and isinstance(tool_response["result"], dict)
        and tool_response["result"].get("retrieval_timestamp") else None,
    )
    return {
        "intent": intent,
        "tool": tool_name,
        "parameters": parameters,
        "clarification": None,
        "tool_call": tool_response,
    }
