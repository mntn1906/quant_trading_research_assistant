"""Application configuration loaded only from environment variables."""

from __future__ import annotations

import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DATABASE_DIR = BASE_DIR / "database"
DATABASE_PATH = DATABASE_DIR / "interactions.db"
CACHE_PATH = DATABASE_DIR / "market_cache.db"
SAMPLE_DATA_PATH = BASE_DIR / "data" / "sample_market_data.csv"

UPSTOX_TOKEN = os.getenv("UPSTOX_ACCESS_TOKEN", "")
TWELVE_DATA_API_KEY = os.getenv("TWELVE_DATA_API_KEY", "")
FINNHUB_API_KEY = os.getenv("FINNHUB_API_KEY", "")
NEWSAPI_KEY = os.getenv("NEWSAPI_KEY", "")

MAX_RETRIES = 2
REQUEST_TIMEOUT_SECONDS = 10

MARKET_PROVIDER = os.getenv("MARKET_DATA_PROVIDER", "sample").lower()
