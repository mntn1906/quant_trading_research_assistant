# QUANTITATIVE TRADING RESEARCH ASSISTANT

## Aim
An educational quantitative-finance assistant that performs deterministic, rule-based research using historical OHLCV data, technical indicators, external news, and long-position risk calculations.

## Features
- Rule-based natural-language intent detection
- Allow-listed structured tool execution
- Strict parameter schema validation
- SMA, EMA, RSI, and rolling-volatility calculations
- Market-data API integration and labelled fallbacks
- SQLite interaction history
- Streamlit dark financial-dashboard interface
- Retry, cache, synthetic fallback, and reliability metrics

## Architecture
The Streamlit application calls `agent.process_query`. The agent detects intent and missing parameters, then calls `tools.execute_tool`. The execution engine validates authorization and schemas, executes an allow-listed function, validates the result, and applies retry rules.

## Project Structure
See `Quant_Trading_Research_Agent/` for modules, data, tests, database, and UI files.

## Technologies
- Python 3.10+
- Streamlit
- pandas
- NumPy
- requests
- SQLite
- pytest

## API Configuration
Copy `.env.example` to `.env`. Enter credentials only in `.env`:

- `UPSTOX_ACCESS_TOKEN`
- `TWELVE_DATA_API_KEY`
- `FINNHUB_API_KEY`
- `NEWSAPI_KEY`
- `MARKET_DATA_PROVIDER=sample`, `twelve_data`, or `upstox`

No credentials are required. The default synthetic/sample mode works offline. API keys are never committed or written to interaction logs.

## Installation

### Windows PowerShell
```powershell
cd .\Quant_Trading_Research_Agent
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

### Linux Fish
```fish
cd Quant_Trading_Research_Agent
python3 -m venv .venv
source .venv/bin/activate.fish
python -m pip install -r requirements.txt
streamlit run app.py
```

## Tests
```bash
pytest -q
```
The tests use synthetic/local data and do not require internet access.

## Sample Queries
- `Get historical data for RELIANCE`
- `Calculate 14-period RSI for TCS`
- `Calculate 20-day SMA for INFY`
- `Find recent financial news about Nvidia`
- `Calculate position size if my maximum risk is 500`
- `Calculate risk-to-reward ratio`

For risk calculations, include all values explicitly, for example:
`Entry 100, stop loss 95, target 110, maximum risk 500`.

## Feature Testing
- **Assistant:** enter sample queries and inspect structured tool calls.
- **Market:** load RELIANCE for a date range and select indicators.
- **Risk:** use entry `100`, stop `95`, target `110`, risk `500`.
- **News:** leave API keys blank to verify the safe no-fabrication response.
- **History:** execute tools and open Interaction History.
- **Reliability:** metrics are calculated only from real interaction/test evidence.

## Limitations
- Upstox integration requires the provider's instrument-token mapping and account endpoint details.
- Fundamentals are detected but return a market-data clarification in this initial implementation.
- News availability depends on credentials.
- Risk outputs are educational assumptions, not recommendations.
- No live order placement or brokerage access is implemented.

## Security Considerations
Only registered tools may execute. External news is treated as untrusted text. User input and tool outputs are validated; API secrets are read only from environment variables and are never logged.
