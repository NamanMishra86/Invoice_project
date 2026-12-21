import sqlite3
from pathlib import Path
from typing import Optional

from .models import Invoice


class InvoiceDatabase:
    def __init__(self, database_path: Path) -> None:
        self.database_path = database_path
        self.connection = sqlite3.connect(str(database_path))
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.create_tables()

    def create_tables(self) -> None:
        self.connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS invoices (
                id INTEGER PRIMARY KEY,
                invoice_number TEXT NOT NULL,
                vendor TEXT NOT NULL,
                invoice_date TEXT NOT NULL,
                currency TEXT NOT NULL,
                subtotal TEXT NOT NULL,
                tax TEXT NOT NULL,
                total TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE (vendor, invoice_number)
            );
            CREATE TABLE IF NOT EXISTS source_scans (
                id INTEGER PRIMARY KEY,
                source_filename TEXT NOT NULL,
                invoice_id INTEGER NULL,
                raw_ocr_text TEXT,
                processing_status TEXT NOT NULL,
                review_reason TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (invoice_id) REFERENCES invoices(id)
            );
            """
        )
        self.connection.commit()

    def close(self) -> None:
        self.connection.close()

    def __enter__(self) -> "InvoiceDatabase":
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()

    def insert_or_find_invoice(self, invoice: Invoice) -> tuple[Optional[int], bool]:
        existing = self.connection.execute(
            """
            SELECT id FROM invoices
            WHERE lower(vendor) = lower(?) AND upper(invoice_number) = upper(?)
            """,
            (invoice.vendor, invoice.invoice_number),
        ).fetchone()
        if existing:
            self.connection.commit()
            return int(existing[0]), True

        cursor = self.connection.execute(
            """
            INSERT OR IGNORE INTO invoices
            (invoice_number, vendor, invoice_date, currency, subtotal, tax, total)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                invoice.invoice_number,
                invoice.vendor,
                invoice.invoice_date,
                invoice.currency,
                str(invoice.subtotal),
                str(invoice.tax),
                str(invoice.total),
            ),
        )
        existing = self.connection.execute(
            """
            SELECT id FROM invoices
            WHERE vendor = ? AND invoice_number = ?
            """,
            (invoice.vendor, invoice.invoice_number),
        ).fetchone()
        self.connection.commit()
        if cursor.rowcount == 1:
            return int(existing[0]), False
        return int(existing[0]) if existing else None, True

    def record_source_scan(
        self,
        source_filename: str,
        raw_ocr_text: str,
        processing_status: str,
        review_reason: Optional[str] = None,
        invoice_id: Optional[int] = None,
    ) -> int:
        cursor = self.connection.execute(
            """
            INSERT INTO source_scans
            (source_filename, invoice_id, raw_ocr_text, processing_status, review_reason)
            VALUES (?, ?, ?, ?, ?)
            """,
            (source_filename, invoice_id, raw_ocr_text, processing_status, review_reason),
        )
        self.connection.commit()
        return int(cursor.lastrowid)
