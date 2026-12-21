from decimal import Decimal

from src.models import Invoice
from src.validator import validate_invoice


def valid_invoice():
    return Invoice(
        invoice_number="INV-001",
        vendor="ACME",
        invoice_date="2024-01-31",
        currency="INR",
        subtotal=Decimal("100.00"),
        tax=Decimal("18.00"),
        total=Decimal("118.00"),
    )


def test_valid_invoice():
    valid, reasons = validate_invoice(valid_invoice())
    assert valid
    assert reasons == []


def test_amount_mismatch():
    invoice = valid_invoice()
    invoice.total = Decimal("119.00")
    valid, reasons = validate_invoice(invoice)
    assert not valid
    assert any("does not equal" in reason for reason in reasons)
