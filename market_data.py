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
        raise ValueError(f"stocks.csv saknar kolumner: {', '.join(sorted(missing))}")
    df = df.dropna(subset=["name", "ticker"]).copy()
    for col in ["name", "ticker", "market"]:
        df[col] = df[col].astype(str).str.strip()
    df["ticker"] = df["ticker"].str.upper()
    return df[(df["ticker"] != "")].drop_duplicates(subset=["ticker"])


def _pct_change(series, sessions_ago):
    series = series.dropna()
    if len(series) <= sessions_ago:
        return None
    old_price = float(series.iloc[-1 - sessions_ago])
    new_price = float(series.iloc[-1])
    if old_price == 0:
        return None
    return (new_price / old_price - 1) * 100


def _fetch_one(row):
    try:
        ticker = yf.Ticker(row.ticker)

        # Daily bars cover longer windows and the last completed trading sessions.
        daily = ticker.history(
            period="1y", interval="1d", auto_adjust=True, actions=False
        )
        if daily.empty or "Close" not in daily:
            return None

        daily_close = daily["Close"].dropna()
        if len(daily_close) < 2:
            return None

        # Intraday bars make the 24-hour figure fresher during an open session.
        intraday = ticker.history(
            period="5d", interval="15m", auto_adjust=True, actions=False
        )
        daily_latest = float(daily_close.iloc[-1])
        daily_previous = float(daily_close.iloc[-2])
        price = daily_latest
        change_24h = (
            (daily_latest / daily_previous - 1) * 100 if daily_previous else None
        )

        if not intraday.empty and "Close" in intraday:
            intra_close = intraday["Close"].dropna()
            if len(intra_close) > 0:
                latest_intraday = float(intra_close.iloc[-1])
                # Use intraday price against the last daily close before today's session.
                latest_day = pd.Timestamp(intraday.index[-1]).date()
                last_daily_day = pd.Timestamp(daily.index[-1]).date()
                if latest_day == last_daily_day and len(daily_close) >= 2:
                    price = latest_intraday
                    change_24h = (
                        (latest_intraday / daily_previous - 1) * 100
                        if daily_previous else None
                    )

        return {
            "name": row.name,
            "ticker": row.ticker,
            "market": row.market,
            "price": price,
            "change_24h": change_24h,
            "change_3d": _pct_change(daily_close, 3),
            "change_5d": _pct_change(daily_close, 5),
            "change_1w": _pct_change(daily_close, 5),
            "change_1mo": _pct_change(daily_close, 21),
            "change_3mo": _pct_change(daily_close, 63),
            "change_6mo": _pct_change(daily_close, 126),
            "change_1y": _pct_change(daily_close, 252),
        }
    except Exception:
        return None


@st.cache_data(ttl=180, show_spinner=False)
def get_market_snapshot(stock_df):
    results = []
    rows = list(stock_df.itertuples(index=False))
    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = [executor.submit(_fetch_one, row) for row in rows]
        for future in as_completed(futures):
            try:
                result = future.result()
                if result:
                    results.append(result)
            except Exception:
                pass
    return pd.DataFrame(results)


@st.cache_data(ttl=180, show_spinner=False)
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
