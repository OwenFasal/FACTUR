import os
import json
import re
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

PRESET_CATEGORIES = {"emisor", "cliente", "concepto"}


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
        connection.execute("""
            CREATE TABLE IF NOT EXISTS presets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                name TEXT NOT NULL COLLATE NOCASE,
                payload TEXT NOT NULL,
                UNIQUE(category, name)
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS number_sequences (
                year INTEGER PRIMARY KEY,
                last_number INTEGER NOT NULL
            )
        """)
        connection.commit()
        return connection
    except sqlite3.Error:
        connection.close()
        raise


def _advance_number_sequence(connection, number):
    match = re.fullmatch(r"(?:[FR]-)?(\d{4})[- ](\d+)", number)
    if not match:
        return
    year, value = int(match.group(1)), int(match.group(2))
    connection.execute(
        "INSERT INTO number_sequences(year, last_number) VALUES(?,?) "
        "ON CONFLICT(year) DO UPDATE SET "
        "last_number = MAX(last_number, excluded.last_number)",
        (year, value),
    )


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
            _advance_number_sequence(connection, payload["number"])
            return cursor.lastrowid
    finally:
        connection.close()


def save_document_once(payload):
    connection = connect()
    try:
        with connection:
            existing = connection.execute(
                "SELECT id, payload FROM documents WHERE doc_number = ? LIMIT 1",
                (payload["number"],),
            ).fetchone()
            if existing:
                if json.loads(existing[1]) != payload:
                    raise ValueError(
                        f"Ya existe un documento con el número {payload['number']}."
                    )
                return existing[0]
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
            _advance_number_sequence(connection, payload["number"])
            return cursor.lastrowid
    finally:
        connection.close()


def save_preset(category, name, payload):
    if category not in PRESET_CATEGORIES:
        raise ValueError(f"Categoría de preset no válida: {category}")
    normalized_name = name.strip()
    if not normalized_name:
        raise ValueError("El preset necesita un nombre.")
    if not isinstance(payload, dict):
        raise ValueError("Los datos del preset no son válidos.")

    connection = connect()
    try:
        with connection:
            cursor = connection.execute(
                "INSERT INTO presets(category, name, payload) VALUES(?,?,?) "
                "ON CONFLICT(category, name) DO UPDATE SET payload = excluded.payload",
                (
                    category,
                    normalized_name,
                    json.dumps(payload, ensure_ascii=False),
                ),
            )
            return cursor.lastrowid
    finally:
        connection.close()


def list_presets(category):
    if category not in PRESET_CATEGORIES:
        raise ValueError(f"Categoría de preset no válida: {category}")
    with closing(connect()) as connection:
        rows = connection.execute(
            "SELECT id, name, payload FROM presets "
            "WHERE category = ? ORDER BY name COLLATE NOCASE",
            (category,),
        ).fetchall()
    return [
        {"id": row[0], "name": row[1], "payload": json.loads(row[2])}
        for row in rows
    ]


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
    if document_type not in {"Factura", "Recibo"}:
        raise ValueError(f"Tipo de documento no válido: {document_type}")

    with closing(connect()) as connection:
        numbers = connection.execute(
            "SELECT doc_number FROM documents",
        ).fetchall()
        sequence = connection.execute(
            "SELECT last_number FROM number_sequences WHERE year = ?",
            (year,),
        ).fetchone()

    existing_numbers = []
    number_pattern = re.compile(rf"^(?:[FR]-)?{year}[- ](\d+)$")
    for (number,) in numbers:
        match = number_pattern.fullmatch(number)
        if match:
            existing_numbers.append(int(match.group(1)))
    if sequence:
        existing_numbers.append(sequence[0])
    return f"{year} {max(existing_numbers, default=0) + 1:03d}"
