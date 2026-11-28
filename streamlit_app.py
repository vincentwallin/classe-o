import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from market_data import load_stock_list, get_market_snapshot, get_price_history
from database import init_db, get_note, save_note

st.set_page_config(
    page_title="BörsRadar",
    page_icon="📉",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Dark terminal-inspired theme. The notes area is black with green text.
st.markdown("""
<style>
:root {
    --bg: #080d14;
    --panel: #0e1721;
    --panel2: #111d29;
    --line: #203344;
    --text: #dce8e5;
    --muted: #82969a;
    --green: #45f58a;
    --red: #ff657a;
}
.stApp { background: var(--bg); color: var(--text); }
[data-testid="stHeader"] { background: rgba(8,13,20,.96); }
[data-testid="stToolbar"] { right: 1rem; }
[data-testid="stSidebar"] {
    background: #080e15;
    border-right: 1px solid var(--line);
}
[data-testid="stSidebar"] > div:first-child { background: #080e15; }
h1,h2,h3 { color: #e5f1ed !important; letter-spacing: -.025em; }
p, label, .stMarkdown { color: var(--text); }
small, .muted { color: var(--muted) !important; }
[data-testid="stMetric"] {
    background: var(--panel);
    border: 1px solid var(--line);
    border-radius: 12px;
    padding: 14px 16px;
}
[data-testid="stMetricLabel"] { color: var(--muted) !important; }
[data-testid="stMetricValue"] { color: #e7f2ef !important; }
.stButton > button, .stDownloadButton > button {
    background: #14251f !important;
    color: var(--green) !important;
    border: 1px solid #28513d !important;
    border-radius: 9px !important;
    font-weight: 650 !important;
}
.stButton > button:hover, .stDownloadButton > button:hover {
    background: #1a3428 !important;
    border-color: var(--green) !important;
}
div[data-baseweb="select"] > div,
div[data-baseweb="input"] > div,
div[data-baseweb="textarea"] > div {
    background: #0d1720 !important;
    border: 1px solid #263d4c !important;
    color: #e5f1ed !important;
    border-radius: 8px !important;
}
div[data-baseweb="select"] * { color: #e5f1ed !important; }
input, textarea { color: #e5f1ed !important; }
textarea {
    background: #020604 !important;
    color: #45f58a !important;
    caret-color: #45f58a !important;
    font-family: Consolas, monospace !important;
    border: 1px solid #214b35 !important;
}
[data-testid="stTextArea"] textarea {
    background: #020604 !important;
    color: #45f58a !important;
    caret-color: #45f58a !important;
    font-family: Consolas, monospace !important;
}
[data-testid="stDataFrame"] {
    border: 1px solid var(--line);
    border-radius: 10px;
    overflow: hidden;
}
hr { border-color: var(--line) !important; }
.hero {
    background: linear-gradient(110deg, #101d28, #0b131c 70%);
    border: 1px solid #203344;
    border-radius: 15px;
    padding: 20px 24px;
    margin-bottom: 18px;
}
.eyebrow {
    color: #45f58a;
    font-family: Consolas, monospace;
    font-size: 11px;
    letter-spacing: .16em;
}
.hero-sub { color: #82969a; margin: 6px 0 0 0; }
.section-note { color: #82969a; font-size: 13px; }
</style>
""", unsafe_allow_html=True)

init_db()
stocks = load_stock_list()
if stocks.empty:
    st.error("stocks.csv innehåller inga aktier.")
    st.stop()

st.markdown("""
<div class="hero">
  <div class="eyebrow">MARKET SCANNER / SWEDEN</div>
  <h1 style="margin:5px 0 0 0;">BörsRadar</h1>
  <p class="hero-sub">Hitta aktierna som faller mest — från senaste dygnet till ett helt år.</p>
</div>
""", unsafe_allow_html=True)

# The built-in Streamlit sidebar is collapsible using the arrow in the top-left.
with st.sidebar:
    st.markdown("## FILTER")
    st.caption("Begränsa vilka aktier som visas.")
    search = st.text_input("Sök bolag eller ticker", placeholder="Ex. Volvo / VOLV")
    markets = ["Alla"] + sorted(stocks["market"].dropna().unique().tolist())
    market = st.selectbox("Marknadsplats", markets)

    period_options = {
        "Senaste 24 timmarna": "24h",
        "Senaste 3 handelsdagarna": "3d",
        "Senaste 5 handelsdagarna": "5d",
        "1 vecka": "1w",
        "1 månad": "1mo",
        "3 månader": "3mo",
        "6 månader": "6mo",
        "1 år": "1y",
    }
    period_label = st.selectbox(
        "Mät kursförändring över",
        list(period_options.keys()),
        index=0,
    )
    period = period_options[period_label]
    min_drop = st.slider("Minsta nedgång (%)", 0, 50, 5)
    only_falling = st.toggle("Visa bara aktier som gått ned", value=True)

    st.divider()
    st.markdown("## ANTECKNINGAR")
    note_stock = st.selectbox("Välj aktie", stocks["name"].tolist(), key="note_stock")
    note_ticker = stocks.loc[stocks["name"] == note_stock, "ticker"].iloc[0]
    note_text = st.text_area(
        "Skriv anteckning",
        value=get_note(note_ticker),
        height=190,
        key=f"note_{note_ticker}",
        placeholder="Skriv dina tankar om aktien här...",
    )
    if st.button("Spara anteckning", use_container_width=True):
        save_note(note_ticker, note_text)
        st.success("Anteckningen har sparats.")

    st.markdown(
        '<p class="section-note">Anteckningar sparas per aktie. '
        'På Streamlit Cloud kan lokal datalagring återställas vid omstart.</p>',
        unsafe_allow_html=True,
    )

# Apply filters to the stock universe.
filtered_stocks = stocks.copy()
if search:
    filtered_stocks = filtered_stocks[
        filtered_stocks["name"].str.contains(search, case=False, na=False)
        | filtered_stocks["ticker"].str.contains(search, case=False, na=False)
    ]
if market != "Alla":
    filtered_stocks = filtered_stocks[filtered_stocks["market"] == market]

head_left, head_right = st.columns([1, 1])
head_left.markdown(f'<p class="section-note">{len(filtered_stocks)} aktier i urvalet</p>',
                   unsafe_allow_html=True)
if head_right.button("↻  Uppdatera kurser", use_container_width=True):
    st.cache_data.clear()

with st.spinner("Hämtar senaste tillgängliga kurser..."):
    snapshot = get_market_snapshot(filtered_stocks)

if snapshot.empty:
    st.warning("Kunde inte hämta några kurser. Kontrollera tickers i stocks.csv.")
    st.stop()

change_col = f"change_{period}"
snapshot["crash"] = snapshot[change_col].notna() & (snapshot[change_col] <= -min_drop)
view = snapshot.copy()
if only_falling:
    view = view[view[change_col] < 0]
view = view.sort_values(change_col, ascending=True, na_position="last")

valid_changes = snapshot[change_col].dropna()
average_change = valid_changes.mean() if not valid_changes.empty else None
worst = view.iloc[0] if not view.empty else None

m1, m2, m3 = st.columns(3)
m1.metric("Aktier med kursdata", len(snapshot))
m2.metric("Nedgångar över gränsen", int(snapshot["crash"].sum()))
m3.metric(
    f"Snittförändring · {period_label}",
    f"{average_change:+.2f}%" if average_change is not None else "—",
)

st.markdown(f"## Största kursfallen")
st.markdown(f'<p class="section-note">Sorterat efter utveckling: {period_label.lower()}.</p>',
            unsafe_allow_html=True)

if view.empty:
    st.info("Inga aktier matchar filtreringen.")
else:
    table = view[[
        "name", "ticker", "market", "price",
        "change_24h", "change_3d", "change_5d",
        "change_1w", "change_1mo", "change_3mo",
    ]].copy()
    table.columns = [
        "Bolag", "Ticker", "Lista", "Kurs (SEK)",
        "24 h", "3 dagar", "5 dagar", "1 vecka", "1 månad", "3 månader",
    ]
    pct_cols = ["24 h", "3 dagar", "5 dagar", "1 vecka", "1 månad", "3 månader"]
    st.dataframe(
        table.style.format(
            {"Kurs (SEK)": "{:.2f}", **{c: "{:+.2f}%" for c in pct_cols}},
            na_rep="—",
        ).map(
            lambda value: "color: #ff657a; font-weight: 600"
            if isinstance(value, (int, float)) and value < 0 else
            ("color: #45f58a" if isinstance(value, (int, float)) and value > 0 else ""),
            subset=pct_cols,
        ),
        use_container_width=True,
        hide_index=True,
    )

st.divider()
st.markdown("## Aktiedetaljer")
detail_names = view["name"].tolist() if not view.empty else snapshot["name"].tolist()
chosen_name = st.selectbox("Välj aktie för graf", detail_names)
chosen = snapshot[snapshot["name"] == chosen_name].iloc[0]

left, right = st.columns([1, 2])
with left:
    st.markdown(f"### {chosen['name']}")
    st.caption(chosen["ticker"])
    st.metric("Senaste kurs", f"{chosen['price']:.2f} SEK")
    selected_change = chosen[change_col]
    st.metric(period_label, f"{selected_change:+.2f}%" if pd.notna(selected_change) else "—")
    note = get_note(chosen["ticker"])
    st.markdown("**Din anteckning**")
    if note.strip():
        st.code(note, language=None)
    else:
        st.caption("Ingen anteckning sparad.")

with right:
    history = get_price_history(chosen["ticker"])
    if history.empty:
        st.info("Historisk graf är inte tillgänglig för den här aktien.")
    else:
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=history["Date"], y=history["Close"],
            mode="lines", name="Kurs",
            line=dict(color="#45f58a", width=2),
            fill="tozeroy", fillcolor="rgba(69,245,138,0.06)",
        ))
        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="#080d14",
            plot_bgcolor="#080d14",
            font=dict(color="#dce8e5"),
            margin=dict(l=8, r=8, t=24, b=8),
            xaxis_title=None,
            yaxis_title="SEK",
            showlegend=False,
            hovermode="x unified",
        )
        fig.update_xaxes(showgrid=True, gridcolor="#1b2b39")
        fig.update_yaxes(showgrid=True, gridcolor="#1b2b39")
        st.plotly_chart(fig, use_container_width=True)

st.caption(
    "Datakälla: Yahoo Finance via yfinance. 24 h jämför senaste tillgängliga intradagskurs "
    "med föregående stängningskurs. 3 och 5 dagar avser handelsdagar. Kurser kan vara "
    "fördröjda och är inte garanterat realtid. Inte investeringsrådgivning."
)

