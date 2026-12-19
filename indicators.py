"""Deterministic technical-indicator calculations."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd


def _close_series(ohlcv: list[dict]) -> pd.Series:
    if not isinstance(ohlcv, list) or not ohlcv:
        raise ValueError("ohlcv must contain at least one row")
    closes = []
    for row in ohlcv:
        if not isinstance(row, dict) or "close" not in row:
            raise ValueError("Each OHLCV row must contain a close value")
        value = float(row["close"])
        if not math.isfinite(value) or value <= 0:
            raise ValueError("OHLCV close values must be finite and positive")
        closes.append(value)
    return pd.Series(closes, dtype="float64")


def technical_indicator_calculator(
    ohlcv: list[dict],
    indicator: str,
    period: int,
) -> dict:
    """Calculate SMA, EMA, RSI or rolling volatility."""
    closes = _close_series(ohlcv)
    indicator = indicator.upper()
    if isinstance(period, bool) or not isinstance(period, int) or period < 2:
        raise ValueError("period must be an integer of at least 2")
    if len(closes) < period:
        raise ValueError(f"At least {period} observations are required")

    if indicator == "SMA":
        values = closes.rolling(window=period, min_periods=period).mean()
        return {"indicator": "SMA", "period": period, "values": values.tolist(), "latest": float(values.iloc[-1]),
                "explanation": f"SMA averages the last {period} closing prices and smooths short-term fluctuations."}
    if indicator == "EMA":
        values = closes.ewm(span=period, adjust=False, min_periods=period).mean()
        return {"indicator": "EMA", "period": period, "values": values.tolist(), "latest": float(values.iloc[-1]),
                "explanation": f"EMA gives more weight to recent closes using a span of {period}."}
    if indicator == "RSI":
        delta = closes.diff()
        gains = delta.clip(lower=0)
        losses = -delta.clip(upper=0)
        average_gain = gains.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
        average_loss = losses.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
        relative_strength = average_gain / average_loss.replace(0, np.nan)
        values = 100 - (100 / (1 + relative_strength))
        if not np.isfinite(values.iloc[-1]):
            latest = 100.0 if average_loss.iloc[-1] == 0 else 0.0
        else:
            latest = float(values.iloc[-1])
        return {"indicator": "RSI", "period": period, "values": values.tolist(), "latest": latest,
                "explanation": f"RSI from 0 to 100 compares recent gains and losses over {period} periods."}
    if indicator == "VOLATILITY":
        returns = closes.pct_change().dropna()
        if len(returns) < period - 1:
            raise ValueError(f"At least {period} observations are required")
        values = returns.rolling(window=period, min_periods=period).std(ddof=1)
        if values.empty or values.isna().all():
            raise ValueError("Not enough observations to calculate volatility")
        return {"indicator": "VOLATILITY", "period": period, "values": values.tolist(),
                "latest": float(values.iloc[-1]),
                "explanation": f"Rolling volatility is the sample standard deviation of {period}-period close-to-close returns."}
    raise ValueError("indicator must be SMA, EMA, RSI or VOLATILITY")
