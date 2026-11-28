# BörsRadar V3

- `streamlit_app.py`: gränssnitt, sökning, kursfall, anteckningar och nyheter
- `market_data.py`: Yahoo Finance-sökning, kurser och historik
- `news_data.py`: Google News RSS
- `database.py`: SQLite-anteckningar
- `stocks.csv`: startlista
- `requirements.txt`: paket

Starta lokalt:
```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

Sökningen kombinerar stocks.csv med Yahoo Finance-sökning efter aktier vars ticker slutar på .ST.
Detta är inte en garanterat komplett lista över alla svenska instrument/marknadsplatser.
Nasdaqs referensdatafiler täcker Nasdaq Nordic men är en separat åtkomstprodukt.

Nyheter hämtas från Google News RSS och cachelagras i 24 timmar. Det är ett nyhetsurval,
inte ett komplett officiellt börsmeddelandeflöde. Fullständig och snabb bevakning kan
kräva avtal/API från exempelvis MFN, Cision eller Nasdaq.

Kurser hämtas via yfinance/Yahoo Finance, kan vara fördröjda och är inte garanterat realtid.
På Streamlit Cloud kan SQLite-anteckningar försvinna vid omstart/omdeploy; extern databas
behövs för beständig lagring.
