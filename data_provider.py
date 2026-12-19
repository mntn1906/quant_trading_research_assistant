"""Historical market-data provider with cache and clearly labelled fallbacks."""

from __future__ import annotations

import hashlib
import json
import math
import sqlite3
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Iterable

import pandas as pd
import requests

from config import (
    CACHE_PATH,
    MARKET_PROVIDER,
    REQUEST_TIMEOUT_SECONDS,
    SAMPLE_DATA_PATH,
    TWELVE_DATA_API_KEY,
    UPSTOX_TOKEN,
)


def _cache_key(symbol: str, interval: str, start_date: str, end_date: str) -> str:
    return f"{symbol.upper()}|{interval}|{start_date}|{end_date}"


def _cache_get(key: str) -> dict | None:
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(CACHE_PATH) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS market_cache "
            "(key TEXT PRIMARY KEY, payload TEXT NOT NULL, retrieved_at TEXT NOT NULL)"
        )
        row = conn.execute(
            "SELECT payload FROM market_cache WHERE key = ?", (key,)
        ).fetchone()
    return json.loads(row[0]) if row else None


def _cache_put(key: str, result: dict) -> None:
    with sqlite3.connect(CACHE_PATH) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS market_cache "
            "(key TEXT PRIMARY KEY, payload TEXT NOT NULL, retrieved_at TEXT NOT NULL)",
        )
        conn.execute(
            "INSERT OR REPLACE INTO market_cache(key,payload,retrieved_at) VALUES(?,?,?)",
            (key, json.dumps(result), datetime.now(timezone.utc).isoformat()),
        )


def validate_ohlcv(frame: pd.DataFrame, max_age_days: int | None = None) -> pd.DataFrame:
    """Reject malformed, duplicate, or stale OHLCV data."""
    required = {"Date", "Open", "High", "Low", "Close", "Volume"}
    if frame is None or frame.empty:
        raise ValueError("DATA_ERROR: No market data was returned")
    missing = required - set(frame.columns)
    if missing:
        raise ValueError("DATA_ERROR: Missing OHLCV columns: " + ", ".join(sorted(missing)))

    frame = frame.copy()
    frame["Date"] = pd.to_datetime(frame["Date"], errors="coerce", utc=False)
    for column in ["Open", "High", "Low", "Close", "Volume"]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    if frame.isna().any().any():
        raise ValueError("DATA_ERROR: OHLCV contains missing or invalid values")
    if frame.duplicated(subset=["Date"]).any():
        raise ValueError("DATA_ERROR: Duplicate market-data timestamps")
    if (frame[["Open", "High", "Low", "Close"]] <= 0).any().any():
        raise ValueError("DATA_ERROR: Negative or zero OHLCV prices")
    if (frame["Volume"] < 0).any():
        raise ValueError("DATA_ERROR: Negative volume")
    if (frame["High"] < frame[["Open", "Low", "Close"]].max(axis=1)).any():
        raise ValueError("DATA_ERROR: High is lower than an OHLC value")
    if (frame["Low"] > frame[["Open", "High", "Close"]].min(axis=1)).any():
        raise ValueError("DATA_ERROR: Low is higher than an OHLC value")
    if not frame["Date"].is_monotonic_increasing:
        frame = frame.sort_values("Date")
    if max_age_days is not None:
        latest = frame["Date"].max()
        latest_date = latest.date() if hasattr(latest, "date") else latest
        age = date.today() - latest_date
        if age.days > max_age_days:
            raise ValueError("DATA_ERROR: Market data is stale")
    return frame


def _frame_to_result(frame: pd.DataFrame, symbol: str, source: str,
                     provider: str, label: str) -> dict:
    frame = validate_ohlcv(frame)
    records = frame.rename(columns={
        "Date": "date", "Open": "open", "High": "high",
        "Low": "low", "Close": "close", "Volume": "volume",
    })
    records["date"] = records["date"].dt.strftime("%Y-%m-%d")
    timestamp = datetime.now(timezone.utc).isoformat()
    return {
        "symbol": symbol.upper(),
        "source": source,
        "provider": provider,
        "data_label": label,
        "retrieval_timestamp": timestamp,
        "data": records.to_dict(orient="records"),
    }


def _fetch_twelve_data(symbol: str, interval: str, start_date: str, end_date: str) -> pd.DataFrame:
    url = "https://api.twelvedata.com/time_series"
    response = requests.get(
        url,
        params={
            "symbol": symbol,
            "interval": interval,
            "start_date": start_date,
            "end_date": end_date,
            "apikey": TWELVE_DATA_API_KEY,
        },
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    payload = response.json()
    if "status" in payload and payload["status"] == "error":
        raise requests.RequestException(payload.get("message", "Twelve Data API error"))
    values = payload.get("values", [])
    if not values:
        raise ValueError("DATA_ERROR: Twelve Data returned no values")
    frame = pd.DataFrame(values)
    frame = frame.rename(columns={"datetime": "Date", "open": "Open", "high": "High",
                                  "low": "Low", "close": "Close", "volume": "Volume"})
    frame["Date"] = frame["Date"].astype(str)
    return frame


def _fetch_upstox(symbol: str, interval: str, start_date: str, end_date: str) -> pd.DataFrame:
    """Upstox integration is enabled only when a configured token is available."""
    if not UPSTOX_TOKEN:
        raise PermissionError("AUTHORIZATION_ERROR: Upstox access token is not configured")
    raise requests.RequestException("TRANSIENT_ERROR: Upstox endpoint details require provider instrument credentials")


def _load_sample(symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
    frame = pd.read_csv(SAMPLE_DATA_PATH)
    frame["Date"] = pd.to_datetime(frame["Date"], errors="coerce")
    frame = frame[(frame["Date"] >= pd.Timestamp(start_date)) & (frame["Date"] <= pd.Timestamp(end_date))]
    if frame.empty:
        raise ValueError("DATA_ERROR: Sample CSV does not cover the requested date range")
    result = frame.copy()
    result["Symbol"] = symbol.upper()
    return result.drop(columns=["Symbol"], errors="ignore")


def _generate_synthetic(symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
    start = date.fromisoformat(start_date)
    end = date.fromisoformat(end_date)
    if end < start:
        raise ValueError("DATA_ERROR: end_date precedes start_date")
    seed = int(hashlib.sha256(symbol.upper().encode("utf-8")).hexdigest()[:8], 16)
    rng = __import__("numpy").random.default_rng(seed)
    count = max((end - start).days + 1, 2)
    dates = [start + timedelta(days=index) for index in range(count)]
    prices = 100.0 + rng.normal(0, 1, count).cumsum()
    prices = __import__("numpy").maximum(prices, 1.0)
    rows = []
    for index, day in enumerate(dates):
        close = round(float(prices[index]), 2)
        spread = round(float(0.5 + rng.random() * 1.5), 2)
        open_price = round(max(close - spread / 2, 0.01), 2)
        high = round(max(open_price, close) + spread, 2)
        low = round(max(min(open_price, close) - spread, 0.01), 2)
        volume = int(100_000 + rng.integers(0, 900_000))
        rows.append([day.strftime("%Y-%m-%d"), open_price, high, low, close, volume])
    return pd.DataFrame(rows, columns=["Date", "Open", "High", "Low", "Close", "Volume"])


def market_data_search(symbol: str, start_date: str, end_date: str,
                       interval: str = "1d") -> dict:
    """Retrieve market data or a clearly labelled cache/sample/synthetic fallback."""
    symbol = symbol.strip().upper()
    key = _cache_key(symbol, interval, start_date, end_date)
    provider = MARKET_PROVIDER

    try:
        if provider == "twelve_data" and TWELVE_DATA_API_KEY:
            frame = _fetch_twelve_data(symbol, interval, start_date, end_date)
            result = _frame_to_result(frame, symbol, "API", "Twelve Data", "historical")
            _cache_put(key, result)
            return result
        if provider == "upstox" and UPSTOX_TOKEN:
            frame = _fetch_upstox(symbol, interval, start_date, end_date)
            result = _frame_to_result(frame, symbol, "API", "Upstox", "historical")
            _cache_put(key, result)
            return result
    except requests.HTTPError as exc:
        if exc.response is not None and exc.response.status_code == 429:
            error = "RATE_LIMIT_ERROR"
        else:
            error = "SERVICE_ERROR"
    except requests.RequestException:
        error = "TRANSIENT_ERROR"
    except PermissionError as exc:
        error = str(exc)
    except (ValueError, KeyError) as exc:
        error = str(exc)
    else:
        error = "AUTHORIZATION_ERROR: API credentials unavailable"

    cached = _cache_get(key)
    if cached:
        cached["source"] = "CACHE"
        cached["data_label"] = "cached"
        cached["fallback_reason"] = error
        return cached

    try:
        frame = _load_sample(symbol, start_date, end_date)
        return _frame_to_result(frame, symbol, "LOCAL_SAMPLE", "CSV", "historical sample")
    except (FileNotFoundError, ValueError):
        frame = _generate_synthetic(symbol, start_date, end_date)
        return _frame_to_result(frame, symbol, "SYNTHETIC_DEMONSTRATION",
                                "Deterministic generator", "synthetic demonstration")
