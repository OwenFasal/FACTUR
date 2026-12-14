import os
import json
import re
import sqlite3
import sys
from contextlib import closing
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
    connection = sqlite3.connect(database_path(), timeout=10)
    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                doc_number TEXT NOT NULL,
                doc_type TEXT NOT NULL,
                created_at TEXT NOT NULL,
                total REAL NOT NULL,
                payload TEXT NOT NULL
            )
        """)
        connection.commit()
        return connection
    except sqlite3.Error:
        connection.close()
        raise


def save_document(payload):
    connection = connect()
    try:
        with connection:
            existing = connection.execute(
                "SELECT 1 FROM documents WHERE doc_number = ? LIMIT 1",
                (payload["number"],),
            ).fetchone()
            if existing:
                raise ValueError(f"Ya existe un documento con el número {payload['number']}.")
            cursor = connection.execute(
                "INSERT INTO documents(doc_number, doc_type, created_at, total, payload) "
                "VALUES(?,?,?,?,?)",
                (
                    payload["number"],
                    payload["type"],
                    payload["date"],
                    payload["total"],
                    json.dumps(payload, ensure_ascii=False),
                ),
            )
            return cursor.lastrowid
    finally:
        connection.close()


def list_documents():
    with closing(connect()) as connection:
        rows = connection.execute(
            "SELECT id, doc_number, doc_type, created_at, total, payload "
            "FROM documents ORDER BY id DESC"
        ).fetchall()
    return [
        {
            "id": row[0],
            "number": row[1],
            "type": row[2],
            "date": row[3],
            "total": row[4],
            "payload": json.loads(row[5]),
        }
        for row in rows
    ]


def delete_document(document_id):
    connection = connect()
    try:
        with connection:
            cursor = connection.execute(
                "DELETE FROM documents WHERE id = ?",
                (document_id,),
            )
            return cursor.rowcount > 0
    finally:
        connection.close()


def next_document_number(document_type, year):
    prefix_by_type = {"Factura": "F", "Recibo": "R"}
    try:
        prefix = prefix_by_type[document_type]
    except KeyError as error:
        raise ValueError(f"Tipo de documento no válido: {document_type}") from error

    number_prefix = f"{prefix}-{year}-"
    with closing(connect()) as connection:
        numbers = connection.execute(
            "SELECT doc_number FROM documents WHERE doc_number LIKE ?",
            (f"{number_prefix}%",),
        ).fetchall()

    existing_numbers = []
    number_pattern = re.compile(rf"^{re.escape(number_prefix)}(\d+)$")
    for (number,) in numbers:
        match = number_pattern.fullmatch(number)
        if match:
            existing_numbers.append(int(match.group(1)))
    return f"{number_prefix}{max(existing_numbers, default=0) + 1:03d}"
