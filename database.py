"""Small SQLite persistence layer for VendorFlow AI."""
from __future__ import annotations
import json
import sqlite3
from pathlib import Path
from typing import Any

DB_PATH = Path(__file__).resolve().parent / "vendorflow.db"


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn



def init_db() -> None:
    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                submitted_at TEXT NOT NULL,
                vendor_name TEXT NOT NULL,
                country TEXT NOT NULL,
                registration_number TEXT NOT NULL,
                tax_id TEXT NOT NULL,
                bank_account_holder TEXT NOT NULL,
                bank_account_number TEXT NOT NULL,
                ifsc_code TEXT NOT NULL,
                business_email TEXT NOT NULL,
                status TEXT NOT NULL,
                explanation TEXT NOT NULL,
                result_json TEXT NOT NULL,
                document_names TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS document_fingerprints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                application_id INTEGER NOT NULL,
                document_name TEXT NOT NULL,
                file_hash TEXT NOT NULL,
                FOREIGN KEY(application_id) REFERENCES applications(id)
            )
        """)


def list_applications() -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute("SELECT * FROM applications ORDER BY id DESC").fetchall()
    return [dict(row) for row in rows]


def save_application(vendor: dict[str, Any], result: dict[str, Any], document_names: list[str], submitted_at: str) -> int:
    fields = ("vendor_name", "country", "registration_number", "tax_id", "bank_account_holder", "bank_account_number", "ifsc_code", "business_email")
    values = [vendor.get(field, "") for field in fields]
    # Never persist a full bank account number in the demo audit database.
    bank_index = fields.index("bank_account_number")
    raw_account = str(values[bank_index])
    values[bank_index] = ("*" * max(0, len(raw_account) - 4) + raw_account[-4:]) if raw_account else ""
    with connect() as conn:
        cursor = conn.execute(
            """INSERT INTO applications
            (submitted_at, vendor_name, country, registration_number, tax_id,
             bank_account_holder, bank_account_number, ifsc_code, business_email,
             status, explanation, result_json, document_names)
             VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            [submitted_at, *values, result["status"], result["explanation"], json.dumps(result), json.dumps(document_names)],
        )
        return int(cursor.lastrowid)


def get_application(application_id: int) -> dict[str, Any] | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM applications WHERE id = ?", (application_id,)).fetchone()
    if row is None:
        return None
    item = dict(row)
    item["result"] = json.loads(item["result_json"])
    item["documents"] = json.loads(item["document_names"])
    return item
def find_duplicate_document_hashes(document_hashes: dict) -> dict:
    """Find fingerprints already recorded for earlier applications."""
    duplicates = {}

    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS document_fingerprints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                application_id INTEGER NOT NULL,
                document_name TEXT NOT NULL,
                file_hash TEXT NOT NULL,
                FOREIGN KEY(application_id) REFERENCES applications(id)
            )
        """)

        for file_hash, document_name in document_hashes.items():
            row = conn.execute(
                """
                SELECT application_id, document_name
                FROM document_fingerprints
                WHERE file_hash = ?
                ORDER BY id
                LIMIT 1
                """,
                (file_hash,)
            ).fetchone()

            if row:
                duplicates[file_hash] = {
                    "application_id": row["application_id"],
                    "document_name": row["document_name"]
                }

    return duplicates


def save_document_fingerprints(
    application_id: int,
    document_hashes: dict
) -> None:
    """Save document fingerprints without storing document contents."""
    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS document_fingerprints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                application_id INTEGER NOT NULL,
                document_name TEXT NOT NULL,
                file_hash TEXT NOT NULL,
                FOREIGN KEY(application_id) REFERENCES applications(id)
            )
        """)

        for file_hash, document_name in document_hashes.items():
            conn.execute(
                """
                INSERT INTO document_fingerprints
                (application_id, document_name, file_hash)
                VALUES (?, ?, ?)
                """,
                (application_id, document_name, file_hash)
            )
