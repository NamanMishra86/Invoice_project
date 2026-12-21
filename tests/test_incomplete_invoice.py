from decimal import Decimal
from pathlib import Path
import tempfile

from src.database import InvoiceDatabase
from src.models import Invoice
from src.validator import validate_invoice


def test_incomplete_invoice_not_inserted():
    invoice = Invoice(
        invoice_number=None,
        vendor="ACME",
        invoice_date="2024-01-31",
        currency="INR",
        subtotal=Decimal("100.00"),
        tax=Decimal("18.00"),
        total=Decimal("118.00"),
    )
    valid, reasons = validate_invoice(invoice)
    assert not valid
    assert any("invoice number" in reason.lower() for reason in reasons)

    with tempfile.TemporaryDirectory() as directory:
        with InvoiceDatabase(Path(directory) / "test.db") as database:
            if valid:
                database.insert_or_find_invoice(invoice)
            count = database.connection.execute("SELECT COUNT(*) FROM invoices").fetchone()[0]
            assert count == 0
