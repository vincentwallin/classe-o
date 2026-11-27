# BörsRadar – Swedish share price drops

## Included files
- `streamlit_app.py` – Streamlit interface and dashboard
- `market_data.py` – downloads prices and calculates changes
- `database.py` – saves notes in SQLite
- `stocks.csv` – the stock universe used by the app
- `requirements.txt` – Python dependencies
- `.gitignore` – files Git should ignore

## Run locally
```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
streamlit run streamlit_app.py
```

## Add the full Aktiekampen universe
Edit `stocks.csv`. Use one row per share:
```csv
name,ticker,market
Company name,TICKER.ST,Main Market
```
Yahoo Finance commonly uses `.ST` for Stockholm listings. Verify the exact ticker
on Yahoo Finance. The included CSV is only a starter list, not a verified complete
Aktiekampen export. A complete list requires an official export or accessible API.

## Deploy using GitHub and Streamlit Community Cloud
1. Create a GitHub repository and upload these files.
2. In Streamlit Community Cloud, select the repository.
3. Set `streamlit_app.py` as the main file and deploy.

Notes are stored in `notes.db`. Local files on hosted Streamlit instances may not
persist across restarts/redeploys; use an external database for durable notes.

## Data limitations
Prices are fetched from Yahoo Finance through `yfinance`. This is not an official
exchange feed and does not guarantee real-time prices. Licensed real-time data
requires a market-data provider and the appropriate exchange permissions.
