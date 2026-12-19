"""SQLite interaction logging."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from typing import Any

from config import DATABASE_PATH


def log_interaction(
    user_query: str,
    selected_intent: str,
    selected_tool: str,
    tool_parameters: dict[str, Any],
    authorization: str,
    provider: str,
    execution_status: str,
    retry_count: int,
    error_category: str | None,
    duration_seconds: float,
    data_source_timestamp: str | None = None,
) -> int:
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    safe_parameters = json.dumps(tool_parameters)
    with sqlite3.connect(DATABASE_PATH) as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS interactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                user_query TEXT NOT NULL,
                selected_intent TEXT,
                selected_tool TEXT,
                tool_parameters TEXT,
                authorization TEXT,
                api_provider TEXT,
                execution_status TEXT,
                retry_count INTEGER,
                error_category TEXT,
                execution_duration REAL,
                data_source_timestamp TEXT
            )"""
        )
        cursor = conn.execute(
            """INSERT INTO interactions (
                timestamp,user_query,selected_intent,selected_tool,tool_parameters,
                authorization,api_provider,execution_status,retry_count,error_category,
                execution_duration,data_source_timestamp
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                datetime.now(timezone.utc).isoformat(), user_query, selected_intent,
                selected_tool, safe_parameters, authorization, provider,
                execution_status, retry_count, error_category, duration_seconds,
                data_source_timestamp,
            ),
        )
        return int(cursor.lastrowid)


def get_interactions(limit: int = 100) -> list[dict]:
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DATABASE_PATH) as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS interactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                user_query TEXT NOT NULL,
                selected_intent TEXT,
                selected_tool TEXT,
                tool_parameters TEXT,
                authorization TEXT,
                api_provider TEXT,
                execution_status TEXT,
                retry_count INTEGER,
                error_category TEXT,
                execution_duration REAL,
                data_source_timestamp TEXT
            )"""
        )
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM interactions ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(row) for row in rows]
