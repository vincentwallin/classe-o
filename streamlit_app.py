import streamlit as st
import pandas as pd
import plotly.express as px

from market_data import load_stock_list, get_market_snapshot, get_price_history
from database import init_db, get_note, save_note

st.set_page_config(page_title="BörsRadar", page_icon="📉", layout="wide",
                   initial_sidebar_state="collapsed")

st.markdown("""
<style>
.stApp{background:#0b1020;color:#e8edf7}
[data-testid="stHeader"]{background:rgba(11,16,32,0)}
[data-testid="stSidebar"]{background:#111a2e;border-right:1px solid #25324b}
[data-testid="stMetric"]{background:#121c31;border:1px solid #263550;padding:14px;border-radius:12px}
.hero{padding:22px 24px;border:1px solid #263550;border-radius:16px;
background:linear-gradient(120deg,#121c31,#10182a);margin-bottom:18px}
.muted{color:#91a0b8}
</style>
""", unsafe_allow_html=True)

init_db()
st.markdown("""
<div class="hero">
<h1 style="margin:0">BörsRadar</h1>
<p class="muted" style="margin:8px 0 0">Find Swedish shares with major price drops.</p>
</div>
""", unsafe_allow_html=True)

stocks = load_stock_list()
if stocks.empty:
    st.error("stocks.csv contains no shares.")
    st.stop()

with st.sidebar:
    st.title("Filters & notes")
    st.caption("Open or close this panel using the arrow in the top-left.")
    search = st.text_input("Search share", placeholder="e.g. Volvo")
    market_options = ["All"] + sorted(stocks["market"].dropna().unique().tolist())
    market = st.selectbox("Marketplace", market_options)
    period_labels = {
        "Today": "1d", "1 week": "1w", "1 month": "1mo",
        "3 months": "3mo", "6 months": "6mo", "1 year": "1y"
    }
    period_label = st.selectbox("Measure price change over", list(period_labels), index=3)
    period = period_labels[period_label]
    crash_limit = st.slider("Minimum drop (%)", 5, 50, 10)
    only_crashes = st.toggle("Only show crashed shares", value=True)

    st.divider()
    st.subheader("Notes")
    note_stock = st.selectbox("Share", stocks["name"].tolist())
    note_ticker = stocks.loc[stocks["name"] == note_stock, "ticker"].iloc[0]
    note_text = st.text_area("Your note", value=get_note(note_ticker), height=140)
    if st.button("Save note", use_container_width=True):
        save_note(note_ticker, note_text)
        st.success("Note saved.")

filtered = stocks.copy()
if search:
    filtered = filtered[
        filtered["name"].str.contains(search, case=False, na=False)
        | filtered["ticker"].str.contains(search, case=False, na=False)
    ]
if market != "All":
    filtered = filtered[filtered["market"] == market]

top_left, top_right = st.columns([1, 1])
top_left.caption(f"{len(filtered)} shares in current selection")
if top_right.button("Refresh prices", type="primary", use_container_width=True):
    st.cache_data.clear()

with st.spinner("Fetching share prices..."):
    snapshot = get_market_snapshot(filtered)

if snapshot.empty:
    st.warning("No prices received. Check the Yahoo Finance tickers in stocks.csv.")
    st.stop()

change_col = f"change_{period}"
snapshot["crash"] = snapshot[change_col] <= -float(crash_limit)
view = snapshot[snapshot["crash"]].copy() if only_crashes else snapshot.copy()
view = view.sort_values(change_col, ascending=True)

avg = snapshot[change_col].dropna().mean()
m1, m2, m3 = st.columns(3)
m1.metric("Shares with price data", len(snapshot))
m2.metric("Drops beyond threshold", int(snapshot["crash"].sum()))
m3.metric(f"Average change · {period_label}",
          f"{avg:+.2f}%" if pd.notna(avg) else "—")

st.subheader("Largest price drops")
if view.empty:
    st.info("No shares match the selected filters.")
else:
    table = view[[
        "name", "ticker", "market", "price", "change_1d", "change_1w",
        "change_1mo", "change_3mo", "change_6mo", "change_1y"
    ]].copy()
    table.columns = [
        "Company", "Ticker", "Market", "Latest price (SEK)", "Today",
        "1 week", "1 month", "3 months", "6 months", "1 year"
    ]
    st.dataframe(
        table.style.format({
            "Latest price (SEK)": "{:.2f}", "Today": "{:+.2f}%",
            "1 week": "{:+.2f}%", "1 month": "{:+.2f}%",
            "3 months": "{:+.2f}%", "6 months": "{:+.2f}%", "1 year": "{:+.2f}%"
        }),
        use_container_width=True, hide_index=True
    )

st.divider()
st.subheader("Share chart")
choices = view["name"].tolist() if not view.empty else snapshot["name"].tolist()
selected_name = st.selectbox("Choose a share", choices)
selected = snapshot[snapshot["name"] == selected_name].iloc[0]
st.markdown(f"### {selected_name} · `{selected['ticker']}`")

left, right = st.columns([1, 2])
with left:
    st.metric("Latest price", f"{selected['price']:.2f} SEK")
    st.metric(f"Change · {period_label}", f"{selected[change_col]:+.2f}%")
    saved_note = get_note(selected["ticker"])
    if saved_note.strip():
        st.info(saved_note)
    else:
        st.caption("No note saved for this share.")

with right:
    history = get_price_history(selected["ticker"])
    if history.empty:
        st.info("Historical price chart unavailable.")
    else:
        fig = px.line(history, x="Date", y="Close",
                      title="Historical price", template="plotly_dark")
        fig.update_layout(
            paper_bgcolor="#0b1020", plot_bgcolor="#0b1020",
            font_color="#e8edf7", margin=dict(l=10, r=10, t=45, b=10),
            xaxis_title="Date", yaxis_title="Price (SEK)"
        )
        st.plotly_chart(fig, use_container_width=True)

st.caption(
    "Source: Yahoo Finance through yfinance. Prices may be delayed; coverage depends "
    "on available Yahoo tickers. This app is not investment advice."
)
