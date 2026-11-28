import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from market_data import load_stock_list, search_swedish_stocks, get_market_snapshot, get_price_history
from news_data import get_market_news, get_company_news
from database import init_db, get_note, save_note

st.set_page_config(page_title="BörsRadar", page_icon="📉", layout="wide")
st.markdown("""
<style>
:root{--bg:#070c12;--panel:#0d151e;--line:#20313e;--text:#dce8e5;--green:#42f58a;--red:#ff667a}
.stApp{background:var(--bg);color:var(--text)}
[data-testid="stHeader"]{background:rgba(7,12,18,.98)}
[data-testid="stSidebar"],[data-testid="stSidebar"]>div:first-child{background:#080e14;border-right:1px solid var(--line)}
h1,h2,h3{color:#e5efeb!important}
[data-testid="stMetric"]{background:var(--panel);border:1px solid var(--line);border-radius:11px;padding:13px}
[data-testid="stMetricLabel"]{color:#83969b!important}
[data-testid="stMetricValue"]{color:#e5efeb!important}
.stButton>button,.stFormSubmitButton>button,.stDownloadButton>button,
button[kind="primary"],button[kind="secondary"],[data-testid^="stBaseButton"]{
 background:#10231a!important;color:#42f58a!important;border:1px solid #28543c!important;
 border-radius:8px!important;box-shadow:none!important;font-weight:650!important}
.stButton>button:hover,.stFormSubmitButton>button:hover,[data-testid^="stBaseButton"]:hover{
 background:#173326!important;border-color:#42f58a!important;color:#72ffab!important}
div[data-baseweb="select"]>div,div[data-baseweb="input"]>div,div[data-baseweb="textarea"]>div{
 background:#0b141c!important;border:1px solid #263b49!important;color:#e4efeb!important;border-radius:8px!important}
div[data-baseweb="select"] *{color:#e4efeb!important}
[data-testid="stTextArea"] textarea{background:#020604!important;color:#42f58a!important;
 -webkit-text-fill-color:#42f58a!important;caret-color:#42f58a!important;
 font-family:Consolas,monospace!important;border:1px solid #24533a!important}
[data-testid="stTextArea"] textarea::placeholder{color:#4c8062!important;-webkit-text-fill-color:#4c8062!important}
[data-testid="stDataFrame"]{border:1px solid var(--line);border-radius:10px;overflow:hidden}
[role="listbox"],[role="option"],[data-baseweb="popover"]>div{background:#0d151e!important;color:#e4efeb!important}
hr{border-color:var(--line)!important}
.hero{background:linear-gradient(110deg,#101d27,#0a121a);border:1px solid #20313e;border-radius:14px;padding:20px 23px;margin-bottom:16px}
.eyebrow,.news-date{color:#42f58a;font:11px Consolas,monospace;letter-spacing:.12em}
.subtle{color:#83969b;font-size:13px}
.news-card{background:#0d151e;border:1px solid #20313e;border-radius:10px;padding:13px 15px;margin:8px 0}
</style>
""", unsafe_allow_html=True)

init_db()
stocks = load_stock_list()
st.markdown('<div class="hero"><div class="eyebrow">MARKET SCANNER / SWEDEN</div><h1>BörsRadar</h1><div class="subtle">Svenska aktier · Kursfall · Bolagsnyheter</div></div>', unsafe_allow_html=True)

st.markdown("### Sök svensk aktie")
query = st.text_input("Bolagsnamn eller ticker", placeholder="Ex. Clas Ohlson, Volvo, Investor eller CLAS-B")
search_results = pd.DataFrame(columns=["name", "ticker", "market"])
if query.strip():
    local = stocks[stocks.name.str.contains(query, case=False, na=False) | stocks.ticker.str.contains(query, case=False, na=False)]
    try:
        found = pd.concat([local, search_swedish_stocks(query)], ignore_index=True).drop_duplicates("ticker")
    except Exception:
        found = local
    search_results = found.copy()
    if found.empty:
        st.info("Inga träffar. Prova ett annat namn eller ticker.")
    else:
        labels = [f"{r['name']} · {r['ticker']} · {r['market']}" for _, r in found.iterrows()]
        chosen = found.iloc[labels.index(st.selectbox("Sökresultat", labels))]
        qdf = pd.DataFrame([{"name":chosen["name"],"ticker":chosen["ticker"],"market":chosen["market"]}])
        q = get_market_snapshot(qdf)
        if not q.empty:
            r = q.iloc[0]
            x,y,z = st.columns(3)
            x.metric("Senaste kurs", f"{r.price:.2f} SEK")
            y.metric("24 timmar", f"{r.change_24h:+.2f}%" if pd.notna(r.change_24h) else "—")
            z.metric("5 handelsdagar", f"{r.change_5d:+.2f}%" if pd.notna(r.change_5d) else "—")
            h = get_price_history(r.ticker, "1mo")
            if not h.empty:
                fig = go.Figure(go.Scatter(x=h.Date,y=h.Close,mode="lines",line=dict(color="#42f58a",width=2)))
                fig.update_layout(template="plotly_dark",paper_bgcolor="#070c12",plot_bgcolor="#070c12",font_color="#dce8e5",margin=dict(l=8,r=8,t=10,b=8),showlegend=False,yaxis_title="SEK")
                st.plotly_chart(fig,use_container_width=True)
            st.caption("Yahoo Finance-sökning kan sakna instrument. Kontrollera alltid ticker och aktieslag.")

st.divider()
with st.sidebar:
    st.markdown("## FILTER")
    markets = ["Alla"] + sorted(stocks.market.dropna().unique().tolist())
    market = st.selectbox("Marknadsplats", markets)
    periods = {"24 timmar":"24h","3 handelsdagar":"3d","5 handelsdagar":"5d","1 vecka":"1w","1 månad":"1mo","3 månader":"3mo","6 månader":"6mo","1 år":"1y"}
    period_label = st.selectbox("Mätperiod", list(periods))
    period = periods[period_label]
    min_drop = st.slider("Minsta nedgång (%)",0,50,5)
    only_down = st.toggle("Visa bara nedgångar",True)
    st.divider()
    st.markdown("## ANTECKNINGAR")
    note_rows = pd.concat(
        [stocks[["name","ticker"]], search_results[["name","ticker"]]],
        ignore_index=True
    ).drop_duplicates("ticker")
    labels = [f"{r.name} · {r.ticker}" for r in note_rows.itertuples(index=False)]
    selected_note = st.selectbox("Välj aktie",labels)
    ticker = note_rows.iloc[labels.index(selected_note)].ticker
    state_key = f"note_{ticker}"
    if state_key not in st.session_state:
        st.session_state[state_key] = get_note(ticker)
    with st.form(f"note_form_{ticker}"):
        st.text_area("Anteckning",key=state_key,height=190,placeholder="Skriv dina tankar, målkurser eller saker att bevaka...")
        if st.form_submit_button("Spara anteckning",use_container_width=True):
            save_note(ticker,st.session_state[state_key])
            st.success("Anteckningen har sparats.")
    st.caption("Anteckningar sparas per aktie. Streamlits lokala lagring kan återställas vid omstart.")

if st.button("↻ Uppdatera kurser och nyheter"):
    st.cache_data.clear()
universe = stocks if market == "Alla" else stocks[stocks.market == market]
with st.spinner("Hämtar kurser..."):
    snap = get_market_snapshot(universe)
st.markdown("## Största kursfallen")
st.markdown(f'<div class="subtle">Sorterat efter {period_label.lower()}.</div>',unsafe_allow_html=True)
if snap.empty:
    st.warning("Kunde inte hämta kurser. Kontrollera tickers och anslutning.")
else:
    col = f"change_{period}"
    snap["crash"] = snap[col].notna() & (snap[col] <= -min_drop)
    view = snap[snap[col] < 0].copy() if only_down else snap.copy()
    view = view.sort_values(col,ascending=True,na_position="last")
    a,b,c = st.columns(3)
    a.metric("Aktier med kursdata",len(snap))
    b.metric(f"Nedgång minst {min_drop}%",int(snap.crash.sum()))
    avg = snap[col].dropna().mean()
    c.metric("Genomsnittlig förändring",f"{avg:+.2f}%" if pd.notna(avg) else "—")
    if view.empty:
        st.info("Inga aktier matchar filtret.")
    else:
        table = view[["name","ticker","market","price","change_24h","change_3d","change_5d","change_1w","change_1mo","change_3mo"]].copy()
        table.columns = ["Bolag","Ticker","Lista","Kurs (SEK)","24 h","3 dagar","5 dagar","1 vecka","1 månad","3 månader"]
        pct = ["24 h","3 dagar","5 dagar","1 vecka","1 månad","3 månader"]
        st.dataframe(table.style.format({"Kurs (SEK)":"{:.2f}",**{p:"{:+.2f}%" for p in pct}},na_rep="—").map(
            lambda v:"color:#ff667a;font-weight:600" if isinstance(v,(int,float)) and v<0 else ("color:#42f58a" if isinstance(v,(int,float)) and v>0 else ""),subset=pct),
            use_container_width=True,hide_index=True)
    details = view if not view.empty else snap
    if not details.empty:
        st.markdown("### Aktiekurs")
        opts = [f"{r['name']} · {r['ticker']}" for _,r in details.iterrows()]
        choice = st.selectbox("Välj aktie för graf",opts)
        row = details.iloc[opts.index(choice)]
        p1,p2 = st.columns(2)
        p1.metric("Senaste kurs",f"{row.price:.2f} SEK")
        v = row[col]
        p2.metric(period_label,f"{v:+.2f}%" if pd.notna(v) else "—")
        hist = get_price_history(row.ticker,"1y")
        if not hist.empty:
            fig = go.Figure(go.Scatter(x=hist.Date,y=hist.Close,mode="lines",line=dict(color="#42f58a",width=2),fill="tozeroy",fillcolor="rgba(66,245,138,.05)"))
            fig.update_layout(template="plotly_dark",paper_bgcolor="#070c12",plot_bgcolor="#070c12",font_color="#dce8e5",margin=dict(l=8,r=8,t=10,b=8),showlegend=False,yaxis_title="SEK")
            st.plotly_chart(fig,use_container_width=True)

st.divider()
st.markdown("## Bolagsnyheter")
st.markdown('<div class="subtle">Nyhetsurval via Google News RSS. Flödet cachelagras i 24 timmar, inte ett komplett officiellt börsmeddelandeflöde.</div>',unsafe_allow_html=True)
news_mode = st.selectbox("Visa nyheter för",["Alla bevakade bolag","Clas Ohlson","Investor","Volvo","Sök bolag"])
if news_mode == "Sök bolag":
    company = st.text_input("Bolagsnamn att bevaka",placeholder="Ex. Hexagon")
elif news_mode == "Clas Ohlson": company = "Clas Ohlson"
elif news_mode == "Investor": company = "Investor AB"
elif news_mode == "Volvo": company = "Volvo AB"
else: company = ""
with st.spinner("Hämtar nyheter..."):
    news = get_company_news(company) if company.strip() else get_market_news()
if news.empty:
    st.info("Inga nyheter hittades.")
else:
    for item in news.head(30).itertuples(index=False):
        date = item.published.strftime("%Y-%m-%d %H:%M") if pd.notna(item.published) else "Datum saknas"
        st.markdown(f'<div class="news-card"><div class="news-date">{date} · {item.source}</div><b>{item.title}</b><br><a href="{item.link}" target="_blank" style="color:#42f58a">Öppna nyheten ↗</a></div>',unsafe_allow_html=True)

st.caption("Kurser: Yahoo Finance via yfinance. 3 och 5 dagar är handelsdagar. 24 h använder intradagsdata där det finns. Nyheter: Google News RSS. Kurser kan vara fördröjda och täckning är inte garanterad. Inte investeringsrådgivning.")

