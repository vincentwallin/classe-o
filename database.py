import sqlite3
from pathlib import Path
DB=Path(__file__).parent/"notes.db"
def _connect():return sqlite3.connect(DB)
def init_db():
    with _connect() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS notes(
        ticker TEXT PRIMARY KEY,note TEXT NOT NULL DEFAULT '',
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
        c.commit()
def get_note(ticker):
    with _connect() as c:
        row=c.execute("SELECT note FROM notes WHERE ticker=?",(ticker,)).fetchone()
    return row[0] if row else ""
def save_note(ticker,note):
    with _connect() as c:
        c.execute("""INSERT INTO notes(ticker,note,updated_at) VALUES(?,?,CURRENT_TIMESTAMP)
        ON CONFLICT(ticker) DO UPDATE SET note=excluded.note,updated_at=CURRENT_TIMESTAMP""",(ticker,note))
        c.commit()
