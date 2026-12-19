from indicators import technical_indicator_calculator


def close_data(count=30):
    return [{"close": 100 + index * 0.5} for index in range(count)]


def test_sma_calculation():
    result = technical_indicator_calculator(close_data(), "SMA", 5)
    assert result["latest"] == 113.5


def test_ema_deterministic():
    data = close_data()
    first = technical_indicator_calculator(data, "EMA", 10)
    second = technical_indicator_calculator(data, "EMA", 10)
    assert first["latest"] == second["latest"]


def test_rsi_range():
    result = technical_indicator_calculator(close_data(), "RSI", 14)
    assert 0 <= result["latest"] <= 100


def test_volatility_and_invalid_period():
    result = technical_indicator_calculator(close_data(), "VOLATILITY", 10)
    assert result["latest"] >= 0
    try:
        technical_indicator_calculator(close_data(), "SMA", 100)
    except ValueError:
        assert True
    else:
        assert False
