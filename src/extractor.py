import re
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Optional

from .models import Invoice


AMOUNT_PATTERN = r"[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?"


def parse_decimal(value: Optional[str]) -> Optional[Decimal]:
    if not value:
        return None
    cleaned = value.strip().replace(",", "").replace(" ", "")
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None


def normalize_amount(text: str) -> Optional[Decimal]:
    match = re.search(AMOUNT_PATTERN, text.replace(",", ""), re.IGNORECASE)
    if not match:
        return None
    return parse_decimal(match.group(0))


def extract_currency(text: str) -> Optional[str]:
    if re.search(r"₹|Rs\.?|INR|^NR$", text, re.IGNORECASE | re.MULTILINE):
        return "INR"
    if re.search(r"\$|USD", text, re.IGNORECASE):
        return "USD"
    return None


def extract_invoice_number(text: str) -> Optional[str]:
    match = re.search(
        r"^\s*(?:invoice(?:\s*(?:no\.?|number|#))?|inv(?:\.|ice)?(?:\s*no\.?)?|bill\s*no\.?)\s*[:\-]\s*([A-Z0-9][A-Z0-9\-\/]*)",
        text,
        re.IGNORECASE | re.MULTILINE,
    )
    return match.group(1).strip() if match else None


def extract_vendor(text: str) -> Optional[str]:
    match = re.search(
        r"^\s*(?:vendor|from)\s*[:\-]\s*(.+?)\s*$",
        text,
        re.IGNORECASE | re.MULTILINE,
    )
    if match:
        return match.group(1).strip()

    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if re.match(r"^\s*(?:invoice|bill|tax invoice|from|vendor)\b", stripped, re.IGNORECASE):
            continue
        if re.search(r"\b(?:invoice|gst|phone|email|address)\b", stripped, re.IGNORECASE):
            continue
        if len(stripped) >= 3:
            return stripped
    return None


def normalize_date(value: str) -> Optional[str]:
    from datetime import datetime

    value = value.strip()
    formats = ("%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d", "%d.%m.%Y")
    for fmt in formats:
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def extract_invoice_date(text: str) -> Optional[str]:
    match = re.search(
        r"\b(?:invoice\s*date|date)\s*[:\-]?\s*([0-9]{4}[\/\-\.][0-9]{1,2}[\/\-\.][0-9]{1,2}|[0-9]{1,2}[\/\-\.][0-9]{1,2}[\/\-\.][0-9]{4})",
        text,
        re.IGNORECASE,
    )
    return normalize_date(match.group(1)) if match else None


def extract_labeled_amount(text: str, labels: tuple[str, ...]) -> Optional[Decimal]:
    label_pattern = "|".join(re.escape(label) for label in labels)
    match = re.search(
        rf"\b(?:{label_pattern})\b\s*[:\-]?\s*(?:₹|Rs\.?|INR|USD|\$)?\s*({AMOUNT_PATTERN})",
        text,
        re.IGNORECASE,
    )
    return parse_decimal(match.group(1)) if match else None


def extract_invoice(text: str, source_filename: str) -> Invoice:
    return Invoice(
        invoice_number=extract_invoice_number(text),
        vendor=extract_vendor(text),
        invoice_date=extract_invoice_date(text),
        currency=extract_currency(text),
        subtotal=extract_labeled_amount(text, ("subtotal", "sub total", "amount before tax")),
        tax=extract_labeled_amount(text, ("tax", "gst", "vat")),
        total=extract_labeled_amount(text, ("total", "grand total", "invoice total", "amount due")),
        source_filename=source_filename,
        raw_ocr_text=text,
    )
