from decimal import Decimal

from src.extractor import extract_invoice


def test_fixed_ocr_text_extraction():
    text = """
    ACME SERVICES
    Invoice No: INV-2024-001
    Invoice Date: 31-01-2024
    Currency: INR
    Subtotal: 1,000.00
    GST: 180.00
    Grand Total: 1,180.00
    """
    invoice = extract_invoice(text, "fixed.png")
    assert invoice.invoice_number == "INV-2024-001"
    assert invoice.vendor == "ACME SERVICES"
    assert invoice.invoice_date == "2024-01-31"
    assert invoice.currency == "INR"
    assert invoice.subtotal == Decimal("1000.00")
    assert invoice.tax == Decimal("180.00")
    assert invoice.total == Decimal("1180.00")
