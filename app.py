"""Streamlit dashboard for the Quantitative Trading Research Assistant."""

from __future__ import annotations

import json
import os
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st

PROJECT_DIR = Path(__file__).resolve().parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from agent import process_query
from config import FINNHUB_API_KEY, MARKET_PROVIDER, NEWSAPI_KEY, TWELVE_DATA_API_KEY, UPSTOX_TOKEN
from data_provider import market_data_search
from indicators import technical_indicator_calculator
from logger import get_interactions
from news import financial_news_search
from risk import risk_analysis_calculator


st.set_page_config(
    page_title="Quantitative Trading Research Assistant",
    page_icon="📈",
    layout="wide",
)

st.markdown(
    """
    <style>
    .stApp { background-color: #0b111d; color: #e6edf7; }
    [data-testid="stSidebar"] { background-color: #111827; }
    .metric-card { padding: 1rem; border: 1px solid #26354a; border-radius: 10px;
                   background: #111827; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("QUANTITATIVE TRADING RESEARCH ASSISTANT")
st.caption("Educational deterministic research tools - not an execution or recommendation system")

tabs = st.tabs([
    "Home Dashboard",
    "AI Research Assistant",
    "Market Analysis",
    "Risk Calculator",
    "Financial News",
    "Interaction History",
    "Reliability Analytics",
])

with tabs[0]:
    st.subheader("Project Overview")
    st.write(
        "This assistant combines rule-based query routing, historical market data, "
        "deterministic indicators, external-news retrieval, and long-position risk calculations."
    )
    market_column, api_column = st.columns(2)
    with market_column:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.write("**Market-data source status**")
        st.write("Configured provider: " + MARKET_PROVIDER)
        st.write("Synthetic/sample fallback: enabled")
        st.markdown("</div>", unsafe_allow_html=True)
    with api_column:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.write("**API connection status**")
        st.write("Upstox: " + ("configured" if UPSTOX_TOKEN else "no credentials"))
        st.write("Twelve Data: " + ("configured" if TWELVE_DATA_API_KEY else "no credentials"))
        st.write("Finnhub/NewsAPI: " +
                 ("configured" if FINNHUB_API_KEY or NEWSAPI_KEY else "no credentials"))
        st.markdown("</div>", unsafe_allow_html=True)
    st.subheader("Recent Interactions")
    recent = get_interactions(5)
    if recent:
        st.dataframe(pd.DataFrame(recent), use_container_width=True)
    else:
        st.info("No interactions logged yet.")

with tabs[1]:
    st.subheader("Natural-language Research")
    query = st.text_area(
        "Enter a research query",
        placeholder="Get historical data for RELIANCE",
    )
    if st.button("Submit Query", type="primary"):
        if not query.strip():
            st.warning("Enter a query before submitting.")
        else:
            response = process_query(query)
            intent_col, tool_col = st.columns(2)
            intent_col.metric("Detected Intent", response["intent"])
            tool_col.metric("Selected Tool", response["tool"] or "None")

            if response["clarification"]:
                st.warning(response["clarification"])
            else:
                st.subheader("Structured Tool Call")
                st.json(response["tool_call"])
                call = response["tool_call"]
                if call["status"] == "SUCCESS":
                    st.success("Execution status: SUCCESS")
                    st.subheader("Final Response")
                    st.json(call["result"])
                else:
                    st.error("Execution status: " + call["status"])
                    st.json(call["error"])

with tabs[2]:
    st.subheader("Market Analysis")
    col1, col2, col3 = st.columns(3)
    symbol = col1.text_input("Stock symbol", value="RELIANCE")
    start_date = col2.date_input("Start date", value=date.today() - timedelta(days=365))
    end_date = col3.date_input("End date", value=date.today())
    if st.button("Load Historical Data"):
        try:
            market = market_data_search(
                symbol, start_date.isoformat(), end_date.isoformat(), "1d"
            )
            frame = pd.DataFrame(market["data"])
            st.caption(
                f"Data source: {market['data_label']} | Provider: {market['provider']} "
                f"| Retrieved: {market['retrieval_timestamp']}"
            )
            st.dataframe(frame, use_container_width=True)
            if "close" in frame:
                st.line_chart(frame.set_index("date")[["close"]])
            indicator_col1, indicator_col2 = st.columns(2)
            period = indicator_col1.slider("Indicator period", 2, 100, 14)
            indicator_name = indicator_col2.selectbox("Indicator", ["SMA", "EMA", "RSI", "VOLATILITY"])
            indicator = technical_indicator_calculator(
                market["data"], indicator_name, period
            )
            st.metric(indicator_name + " latest", round(indicator["latest"], 4))
            st.write(indicator["explanation"])
        except Exception as exc:
            st.error(str(exc))

with tabs[3]:
    st.subheader("Long-position Risk Calculator")
    entry = st.number_input("Entry price", min_value=0.01, value=100.0, step=0.01)
    stop = st.number_input("Stop-loss", min_value=0.01, value=95.0, step=0.01)
    target = st.number_input("Target price", min_value=0.01, value=110.0, step=0.01)
    cash_risk = st.number_input("Maximum cash risk", min_value=0.01, value=500.0, step=10.0)
    if st.button("Calculate Risk"):
        try:
            risk = risk_analysis_calculator(entry, stop, target, cash_risk)
            c1, c2, c3 = st.columns(3)
            c1.metric("Risk per unit", f"{risk['risk_per_unit']:.2f}")
            c2.metric("Position quantity", risk["maximum_position_quantity"])
            c3.metric("Risk-to-reward", f"1:{risk['risk_to_reward_ratio']:.2f}")
            st.write("Potential reward per unit:", f"{risk['potential_reward_per_unit']:.2f}")
            st.write("Total planned cash risk:", f"{risk['total_planned_cash_risk']:.2f}")
            st.caption(risk["disclaimer"])
        except ValueError as exc:
            st.error(str(exc))

with tabs[4]:
    st.subheader("Financial News")
    company = st.text_input("Company or symbol", value="Nvidia")
    if st.button("Search News"):
        result = financial_news_search(company)
        st.caption(f"Provider: {result['provider']} | {result['data_label']}")
        st.warning(result["warning"])
        if result["articles"]:
            for article in result["articles"]:
                st.markdown(
                    f"**{article['headline']}**  \n"
                    f"{article['publisher']} | {article['publication_date']}  "
                    f"[Source]({article['url']})"
                )
        else:
            st.info("No news articles are available in the current configuration.")

with tabs[5]:
    st.subheader("Interaction History")
    interactions = get_interactions(100)
    if interactions:
        frame = pd.DataFrame(interactions)
        st.dataframe(frame, use_container_width=True)
    else:
        st.info("No interaction history available.")

with tabs[6]:
    st.subheader("Reliability Analytics")
    interactions = get_interactions(100)
    if not interactions:
        st.info("Insufficient interaction data: all metrics are unavailable.")
    else:
        total = len(interactions)
        success = sum(row["execution_status"] == "SUCCESS" for row in interactions)
        rejected = sum(row["execution_status"] in {"REJECTED", "CLARIFICATION_REQUIRED"} for row in interactions)
        recovered = sum(row["retry_count"] > 0 and row["execution_status"] == "SUCCESS" for row in interactions)
        retried = sum(row["retry_count"] > 0 for row in interactions)
        fallback = sum(
            row["tool_parameters"] and "SYNTHETIC" in str(row["tool_parameters"]).upper()
            for row in interactions
        )
        metric_data = {
            "API Success Rate": round(100 * success / total, 2),
            "Schema Rejection Rate": round(100 * rejected / total, 2),
            "Retry Recovery Rate": round(100 * recovered / retried, 2) if retried else None,
            "Fallback Success Rate": None,
            "Tool Selection Accuracy": None,
            "Security Pass Rate": None,
            "Data Validation Pass Rate": None,
        }
        for name, value in metric_data.items():
            label = "Insufficient data" if value is None else f"{value:.2f}%"
            st.metric(name, label)
