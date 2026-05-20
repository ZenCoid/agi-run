import sqlite3
import json

DB_PATH = "memory.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS runs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        data TEXT
    )
    """)

    conn.commit()
    conn.close()


def save_memory(state):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("INSERT INTO runs(data) VALUES (?)",
                (json.dumps(state),))

    conn.commit()
    conn.close()