from decimal import Decimal
from typing import Optional

from .models import Invoice

ROUNDING_TOLERANCE = Decimal("0.01")


def validate_invoice(invoice: Invoice) -> tuple[bool, list[str]]:
    reasons: list[str] = []

    if not invoice.invoice_number:
        reasons.append("Missing invoice number")
    if not invoice.vendor:
        reasons.append("Missing vendor")
    if not invoice.invoice_date:
        reasons.append("Missing or invalid invoice date")
    if not invoice.currency:
        reasons.append("Missing or unsupported currency")

    for field_name in ("subtotal", "tax", "total"):
        value = getattr(invoice, field_name)
        if value is None:
            reasons.append(f"Missing {field_name}")
        elif not isinstance(value, Decimal):
            reasons.append(f"Invalid decimal value for {field_name}")

    if invoice.subtotal is not None and invoice.tax is not None and invoice.total is not None:
        difference = abs((invoice.subtotal + invoice.tax) - invoice.total)
        if difference > ROUNDING_TOLERANCE:
            reasons.append(
                "Subtotal + tax does not equal total "
                f"(difference: {difference}; tolerance: {ROUNDING_TOLERANCE})"
            )

    return not reasons, reasons
