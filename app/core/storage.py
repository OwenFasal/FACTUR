import json
import sqlite3
import os
import sys
from pathlib import Path

def database_path():
    if sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support" / "FACTUR"
    elif os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming")) / "FACTUR"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "FACTUR"
    base.mkdir(parents=True, exist_ok=True)
    return base / "factur.db"

def connect():
    con = sqlite3.connect(database_path())
    con.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doc_number TEXT NOT NULL,
            doc_type TEXT NOT NULL,
            created_at TEXT NOT NULL,
            total REAL NOT NULL,
            payload TEXT NOT NULL
        )
    """)
    con.commit()
    return con

def save_document(payload):
    con = connect()
    con.execute(
        "INSERT INTO documents(doc_number, doc_type, created_at, total, payload) VALUES(?,?,?,?,?)",
        (payload["number"], payload["type"], payload["date"], payload["total"], json.dumps(payload, ensure_ascii=False))
    )
    con.commit()
    con.close()
