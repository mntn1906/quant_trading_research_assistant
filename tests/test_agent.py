from agent import detect_intent, extract_indicator, extract_period, process_query
from tools import execute_tool


def test_intent_detection():
    assert detect_intent("Get historical data for RELIANCE") == "MARKET_DATA"
    assert detect_intent("Calculate 14-period RSI for TCS") == "TECHNICAL_INDICATOR"
    assert detect_intent("Find recent financial news about Nvidia") == "FINANCIAL_NEWS"
    assert detect_intent("Calculate position size with maximum risk 500") == "RISK_ANALYSIS"
    assert detect_intent("What is the weather?") == "UNKNOWN"


def test_indicator_and_period_extraction():
    assert extract_indicator("Calculate 14-period RSI for TCS") == "RSI"
    assert extract_period("Calculate 20-day and 50-day moving averages") == 20


def test_missing_risk_parameters_ask_clarification():
    response = process_query("Calculate position size if my maximum risk is 500")
    assert response["clarification"]
    assert "entry price" in response["clarification"]


def test_unknown_tool_authorization():
    result = execute_tool("os.system", {"command": "whoami"})
    assert result["status"] == "REJECTED"
    assert result["error"]["category"] == "AUTHORIZATION_ERROR"
