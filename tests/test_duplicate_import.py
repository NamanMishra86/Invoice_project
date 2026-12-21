from decimal import Decimal
from pathlib import Path
import tempfile

from src.database import InvoiceDatabase
from src.models import Invoice


def test_duplicate_preserves_both_source_scans():
    with tempfile.TemporaryDirectory() as directory:
        database_path = Path(directory) / "test.db"
        with InvoiceDatabase(database_path) as database:
            invoice = Invoice(
                invoice_number="INV-1",
                vendor="ACME",
                invoice_date="2024-01-31",
                currency="USD",
                subtotal=Decimal("90.00"),
                tax=Decimal("10.00"),
                total=Decimal("100.00"),
            )
            invoice_id, duplicate = database.insert_or_find_invoice(invoice)
            assert not duplicate
            database.record_source_scan("invoice-1.png", "raw one", "valid", invoice_id=invoice_id)

            invoice_id_2, duplicate_2 = database.insert_or_find_invoice(invoice)
            assert duplicate_2
            assert invoice_id_2 == invoice_id
            database.record_source_scan("invoice-1-copy.png", "raw copy", "duplicate", invoice_id=invoice_id_2)

            invoice_count = database.connection.execute("SELECT COUNT(*) FROM invoices").fetchone()[0]
            scan_count = database.connection.execute("SELECT COUNT(*) FROM source_scans").fetchone()[0]
            assert invoice_count == 1
            assert scan_count == 2
