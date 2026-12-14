import json
import sqlite3
from pathlib import Path
from PySide6.QtCore import QStandardPaths

def database_path():
    base = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation))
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
