from dataclasses import asdict, dataclass
from decimal import Decimal
from typing import Optional


@dataclass
class Invoice:
    invoice_number: Optional[str] = None
    vendor: Optional[str] = None
    invoice_date: Optional[str] = None
    currency: Optional[str] = None
    subtotal: Optional[Decimal] = None
    tax: Optional[Decimal] = None
    total: Optional[Decimal] = None
    source_filename: Optional[str] = None
    raw_ocr_text: str = ""

    def to_dict(self) -> dict:
        data = asdict(self)
        for key in ("subtotal", "tax", "total"):
            value = getattr(self, key)
            data[key] = str(value) if value is not None else None
        return data
