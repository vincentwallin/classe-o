from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd
import streamlit as st
import yfinance as yf

STOCK_FILE = Path(__file__).parent / "stocks.csv"


def load_stock_list():
    df = pd.read_csv(STOCK_FILE)
    required = {"name", "ticker", "market"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns in stocks.csv: {', '.join(sorted(missing))}")
    df = df.dropna(subset=["name", "ticker"]).copy()
    for col in ["name", "ticker", "market"]:
        df[col] = df[col].astype(str).str.strip()
    df["ticker"] = df["ticker"].str.upper()
    return df[(df["ticker"] != "")].drop_duplicates(subset=["ticker"])


def _return_percent(close, sessions):
    close = close.dropna()
    if len(close) < 2:
        return None
    start = float(close.iloc[max(0, len(close) - 1 - sessions)])
    end = float(close.iloc[-1])
    return ((end / start) - 1) * 100 if start else None


def _fetch_one(row):
    try:
        hist = yf.Ticker(row.ticker).history(
            period="1y", interval="1d", auto_adjust=True, actions=False
        )
        if hist.empty or "Close" not in hist:
            return None
        close = hist["Close"].dropna()
        if len(close) < 2:
            return None
        latest, previous = float(close.iloc[-1]), float(close.iloc[-2])
        return {
            "name": row.name, "ticker": row.ticker, "market": row.market,
            "price": latest,
            "change_1d": ((latest / previous) - 1) * 100 if previous else None,
            "change_1w": _return_percent(close, 5),
            "change_1mo": _return_percent(close, 21),
            "change_3mo": _return_percent(close, 63),
            "change_6mo": _return_percent(close, 126),
            "change_1y": _return_percent(close, 252),
        }
    except Exception:
        return None


@st.cache_data(ttl=300, show_spinner=False)
def get_market_snapshot(stock_df):
    results = []
    rows = list(stock_df.itertuples(index=False))
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(_fetch_one, row) for row in rows]
        for future in as_completed(futures):
            result = future.result()
            if result:
                results.append(result)
    return pd.DataFrame(results)


@st.cache_data(ttl=300, show_spinner=False)
def get_price_history(ticker):
    try:
        hist = yf.Ticker(ticker).history(
            period="1y", interval="1d", auto_adjust=True, actions=False
        )
        if hist.empty:
            return pd.DataFrame()
        result = hist[["Close"]].dropna().reset_index()
        date_col = "Date" if "Date" in result.columns else "Datetime"
        result = result.rename(columns={date_col: "Date"})
        result["Date"] = pd.to_datetime(result["Date"]).dt.tz_localize(None)
        return result
    except Exception:
        return pd.DataFrame()
