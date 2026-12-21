import csv
import json
from decimal import Decimal

from src.report import write_csv, write_json


def test_json_and_csv_reports(tmp_path):
    result = {
        "source_filename": "invoice.png",
        "extracted_fields": {
            "invoice_number": "INV-1",
            "subtotal": Decimal("12.50"),
        },
        "validation_status": "valid",
        "duplicate_status": False,
        "processing_status": "valid",
        "review_reasons": [],
        "invoice_database_id": 1,
    }

    json_path = tmp_path / "results.json"
    csv_path = tmp_path / "results.csv"
    write_json(json_path, [result])
    write_csv(csv_path, [result])

    assert json.loads(json_path.read_text(encoding="utf-8"))[0]["extracted_fields"]["subtotal"] == "12.50"
    with csv_path.open(encoding="utf-8-sig", newline="") as csv_file:
        rows = list(csv.DictReader(csv_file))
    assert rows[0]["invoice_number"] == "INV-1"
    assert rows[0]["subtotal"] == "12.50"
