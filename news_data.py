from urllib.parse import quote_plus
import xml.etree.ElementTree as ET
import pandas as pd
import requests
import streamlit as st

RSS="https://news.google.com/rss/search?q={}&hl=sv&gl=SE&ceid=SE:sv"

def _fetch(query):
    url=RSS.format(quote_plus(query))
    r=requests.get(url,headers={"User-Agent":"Mozilla/5.0 BörsRadar"},timeout=20)
    r.raise_for_status()
    root=ET.fromstring(r.content); rows=[]
    for item in root.findall(".//item"):
        title=item.findtext("title",default="").strip()
        link=item.findtext("link",default="").strip()
        src=item.find("source")
        source=src.text.strip() if src is not None and src.text else "Google News"
        try: published=pd.to_datetime(item.findtext("pubDate"),utc=True).tz_convert("Europe/Stockholm")
        except Exception: published=pd.NaT
        if title and link:rows.append({"title":title,"link":link,"source":source,"published":published})
    return pd.DataFrame(rows,columns=["title","link","source","published"])

@st.cache_data(ttl=86400,show_spinner=False)
def get_market_news():
    qs=[
      'svenska börsbolag pressmeddelande rapport delårsrapport',
      'Nasdaq Stockholm bolagsmeddelande rapport börsnoterat',
      'svenska börsbolag Q2 Q3 kvartalsrapport',
      'Investor AB Volvo Clas Ohlson pressmeddelande rapport'
    ]
    frames=[]
    for q in qs:
        try:frames.append(_fetch(q))
        except Exception:pass
    if not frames:return pd.DataFrame(columns=["title","link","source","published"])
    d=pd.concat(frames,ignore_index=True).drop_duplicates("link")
    return d.sort_values("published",ascending=False,na_position="last")

@st.cache_data(ttl=86400,show_spinner=False)
def get_company_news(company):
    try:
        q=f'"{company}" (rapport OR delårsrapport OR pressmeddelande OR börsmeddelande OR resultat OR nyhet)'
        return _fetch(q).sort_values("published",ascending=False,na_position="last")
    except Exception:return pd.DataFrame(columns=["title","link","source","published"])
