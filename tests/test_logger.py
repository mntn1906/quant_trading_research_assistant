from logger import get_interactions, log_interaction


def test_interaction_logging(tmp_path, monkeypatch):
    import config
    from pathlib import Path

    db_path = tmp_path / "test.db"
    monkeypatch.setattr(config, "DATABASE_PATH", db_path)

    import logger
    monkeypatch.setattr(logger, "DATABASE_PATH", db_path)
    log_id = logger.log_interaction(
        "Get historical data for TCS",
        "MARKET_DATA",
        "market_data_search",
        {"symbol": "TCS", "interval": "1d"},
        "ALLOWED",
        "CSV",
        "SUCCESS",
        0,
        None,
        0.01,
        "2025-01-01",
    )
    assert log_id >= 1
    rows = logger.get_interactions(10)
    assert rows[0]["user_query"] == "Get historical data for TCS"
