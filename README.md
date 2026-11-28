# vet_inte

Mörk Streamlit-dashboard för att hitta svenska aktier med störst kursfall.

## Filer
- `streamlit_app.py` – gränssnitt, tabell, filter, graf och anteckningspanel
- `market_data.py` – hämtar kurser och räknar kursförändringar
- `database.py` – sparar anteckningar i SQLite
- `stocks.csv` – aktielistan
- `requirements.txt` – Python-beroenden

## Starta lokalt
```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

## Kursperioder
- 24 timmar: senaste tillgängliga intradagskurs jämförd med föregående stängningskurs
- 3 och 5 dagar: handelsdagar, baserat på dagliga stängningskurser
- 1 vecka, 1, 3 och 6 månader samt 1 år

Yahoo Finance-data är inte garanterat realtid. Den inkluderade `stocks.csv` är en
startlista med exempelbolag, inte en verifierad komplett lista över Aktiekampens aktier.
Lägg till resterande bolag med korrekta Yahoo Finance-tickers.

## GitHub / Streamlit Cloud
Lägg samtliga filer i samma rotmapp i GitHub. Se till att filnamnen behåller
ändelserna `.py`, `.csv` och `.txt`. Välj `streamlit_app.py` som huvudfil i Streamlit Cloud.

SQLite-filen kan försvinna vid omstart eller omdeploy på Streamlit Cloud. För
beständig anteckningslagring behöver appen kopplas till en extern databas.
