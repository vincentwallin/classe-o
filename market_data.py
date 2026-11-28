from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import pandas as pd
import requests
import streamlit as st
import yfinance as yf

STOCK_FILE = Path(__file__).parent / "stocks.csv"
SEARCH_URL = "https://query1.finance.yahoo.com/v1/finance/search"

def load_stock_list():
    df = pd.read_csv(STOCK_FILE)
    required = {"name","ticker","market"}
    if required - set(df.columns):
        raise ValueError("stocks.csv måste ha kolumnerna name,ticker,market")
    for c in required:
        df[c] = df[c].fillna("").astype(str).str.strip()
    df["ticker"] = df.ticker.str.upper()
    return df[df.ticker != ""].drop_duplicates("ticker")

@st.cache_data(ttl=86400,show_spinner=False)
def search_swedish_stocks(query):
    response = requests.get(SEARCH_URL,params={"q":query,"quotesCount":30,"newsCount":0},
        headers={"User-Agent":"Mozilla/5.0"},timeout=15)
    response.raise_for_status()
    rows=[]
    for q in response.json().get("quotes",[]):
        symbol=q.get("symbol","").upper()
        if q.get("quoteType")=="EQUITY" and symbol.endswith(".ST"):
            rows.append({"name":q.get("shortname") or q.get("longname") or symbol,
                         "ticker":symbol,"market":q.get("exchDisp") or q.get("exchange") or "Sverige"})
    return pd.DataFrame(rows,columns=["name","ticker","market"])

def _pct(s,n):
    s=s.dropna()
    if len(s)<=n:return None
    old=float(s.iloc[-1-n]); new=float(s.iloc[-1])
    return (new/old-1)*100 if old else None

def _one(row):
    try:
        t=yf.Ticker(row.ticker)
        daily=t.history(period="1y",interval="1d",auto_adjust=True,actions=False)
        if daily.empty:return None
        close=daily.Close.dropna()
        if len(close)<2:return None
        prev=float(close.iloc[-2]); last=float(close.iloc[-1]); price=last
        change=((last/prev)-1)*100 if prev else None
        try:
            intra=t.history(period="5d",interval="15m",auto_adjust=True,actions=False)
            if not intra.empty and not intra.Close.dropna().empty:
                intrap=float(intra.Close.dropna().iloc[-1])
                if pd.Timestamp(intra.index[-1]).date()==pd.Timestamp(daily.index[-1]).date():
                    price=intrap
                    change=((intrap/prev)-1)*100 if prev else None
        except Exception:pass
        return {"name":row.name,"ticker":row.ticker,"market":row.market,"price":price,
            "change_24h":change,"change_3d":_pct(close,3),"change_5d":_pct(close,5),
            "change_1w":_pct(close,5),"change_1mo":_pct(close,21),
            "change_3mo":_pct(close,63),"change_6mo":_pct(close,126),"change_1y":_pct(close,252)}
    except Exception:return None

@st.cache_data(ttl=180,show_spinner=False)
def get_market_snapshot(df):
    rows=list(df.itertuples(index=False)); results=[]
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures=[pool.submit(_one,r) for r in rows]
        for f in as_completed(futures):
            try:
                x=f.result()
                if x:results.append(x)
            except Exception:pass
    return pd.DataFrame(results)

@st.cache_data(ttl=180,show_spinner=False)
def get_price_history(ticker,period="1y"):
    try:
        interval="5m" if period=="1d" else "1d"
        h=yf.Ticker(ticker).history(period=period,interval=interval,auto_adjust=True,actions=False)
        if h.empty:return pd.DataFrame()
        d=h[["Close"]].dropna().reset_index()
        col="Datetime" if "Datetime" in d.columns else "Date"
        d=d.rename(columns={col:"Date"})
        d["Date"]=pd.to_datetime(d.Date).dt.tz_localize(None)
        return d
    except Exception:return pd.DataFrame()
