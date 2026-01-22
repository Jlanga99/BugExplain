import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "bugexplain_users.db"


def get_connection():
    return sqlite3.connect(DB_PATH, check_same_thread=False)


def _columns(cur, table: str):
    cur.execute(f"PRAGMA table_info({table})")
    return {row[1] for row in cur.fetchall()}


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    # users table (bcrypt)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL
    )
    """)

    # history table (now stores full analysis + original inputs)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        title TEXT NOT NULL,
        body TEXT NOT NULL,
        summary TEXT NOT NULL,
        severity TEXT NOT NULL,
        confidence INTEGER NOT NULL,
        references_json TEXT,
        breakdown_json TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # ---- Auto-migration: add missing columns if DB existed before ----
    cols = _columns(cur, "history")

    if "body" not in cols:
        cur.execute("ALTER TABLE history ADD COLUMN body TEXT")
        cur.execute("UPDATE history SET body='' WHERE body IS NULL")

    if "references_json" not in cols:
        cur.execute("ALTER TABLE history ADD COLUMN references_json TEXT")

    if "breakdown_json" not in cols:
        cur.execute("ALTER TABLE history ADD COLUMN breakdown_json TEXT")

    conn.commit()
    conn.close()
