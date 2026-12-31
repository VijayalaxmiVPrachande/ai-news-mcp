import sqlite3
from contextlib import closing
from pathlib import Path

DB_PATH = Path(__file__).with_name("news.db")

def connect():
    con = sqlite3.connect(DB_PATH)
    con.execute("""CREATE TABLE IF NOT EXISTS news (
        link TEXT PRIMARY KEY, source TEXT, title TEXT,
        date TEXT, summary TEXT)""")
    return con

def save_items(items: list[dict]) -> int:
    rows = [{**i, "date": i["date"].isoformat()} for i in items]
    with closing(connect()) as con, con:
        con.executemany("""INSERT OR IGNORE INTO news
            VALUES (:link, :source, :title, :date, :summary)""", rows)
        return con.total_changes  # number of new rows

def search(word: str) -> list[tuple]:
    pattern = f"%{word}%"
    with closing(connect()) as con:
        return con.execute("""SELECT date, source, title, link FROM news
            WHERE title LIKE ? OR summary LIKE ?
            ORDER BY date DESC LIMIT 10""", (pattern, pattern)).fetchall()