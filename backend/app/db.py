import sqlite3, json, os
from contextlib import contextmanager

def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn

def init_db(path):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with connect(path) as c:
        c.execute('''CREATE TABLE IF NOT EXISTS playbook (
            id INTEGER PRIMARY KEY AUTOINCREMENT, filename TEXT, text_content TEXT,
            version INTEGER DEFAULT 1, is_active INTEGER DEFAULT 1, uploaded_by TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS contracts (
            id INTEGER PRIMARY KEY AUTOINCREMENT, filename TEXT, doc_type TEXT, text_content TEXT,
            status TEXT DEFAULT 'uploaded', result_json TEXT, created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT UNIQUE NOT NULL,
            role TEXT NOT NULL, password_hash TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )''')
        existing = {row[1] for row in c.execute("PRAGMA table_info(playbook)").fetchall()}
        for name, definition in {
            "version": "INTEGER DEFAULT 1",
            "is_active": "INTEGER DEFAULT 1",
            "uploaded_by": "TEXT",
        }.items():
            if name not in existing:
                c.execute(f"ALTER TABLE playbook ADD COLUMN {name} {definition}")
        c.commit()
