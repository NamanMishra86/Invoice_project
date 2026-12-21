
import csv
import json
from decimal import Decimal
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
from openpyxl.utils import get_column_letter


def _json_default(value):
    if isinstance(value, Decimal):
        return str(value)
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def write_json(path, results):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(results, indent=2, ensure_ascii=False, default=_json_default),
        encoding="utf-8",
    )


def write_csv(path, results):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "source_filename",
        "invoice_number",
        "vendor",
        "invoice_date",
        "currency",
        "subtotal",
        "tax",
        "total",
        "validation_status",
        "duplicate_status",
        "processing_status",
        "review_reasons",
        "invoice_database_id",
    ]

    with path.open("w", newline="", encoding="utf-8-sig") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()
        for item in results:
            fields = item.get("extracted_fields", {})
            writer.writerow(
                {
                    "source_filename": item.get("source_filename"),
                    "invoice_number": fields.get("invoice_number"),
                    "vendor": fields.get("vendor"),
                    "invoice_date": fields.get("invoice_date"),
                    "currency": fields.get("currency"),
                    "subtotal": fields.get("subtotal"),
                    "tax": fields.get("tax"),
                    "total": fields.get("total"),
                    "validation_status": item.get("validation_status"),
                    "duplicate_status": item.get("duplicate_status"),
                    "processing_status": item.get("processing_status"),
                    "review_reasons": "; ".join(item.get("review_reasons", [])),
                    "invoice_database_id": item.get("invoice_database_id"),
                }
            )


def write_excel(path, results):
    wb = Workbook()
    ws = wb.active
    ws.title = "Invoice Report"

    headers = [
        "Source File", "Invoice No.", "Vendor", "Date", "Currency",
        "Subtotal", "Tax", "Total", "Validation", "Duplicate",
        "Processing Status", "Review Reason", "DB ID"
    ]

    ws.append(headers)

    for item in results:
        fields = item.get("extracted_fields", {})

        ws.append([
            item.get("source_filename"),
            fields.get("invoice_number"),
            fields.get("vendor"),
            fields.get("invoice_date"),
            fields.get("currency"),
            fields.get("subtotal"),
            fields.get("tax"),
            fields.get("total"),
            item.get("validation_status"),
            "Yes" if item.get("duplicate_status") else "No",
            item.get("processing_status"),
            "; ".join(item.get("review_reasons", [])),
            item.get("invoice_database_id"),
        ])

    # Professional header style
    header_fill = PatternFill(
        fill_type="solid",
        fgColor="1F4E78"
    )

    for cell in ws[1]:
        cell.font = Font(color="FFFFFF", bold=True)
        cell.fill = header_fill
        cell.alignment = Alignment(
            horizontal="center",
            vertical="center"
        )

    # Status colors
    for row in range(2, ws.max_row + 1):
        status = ws.cell(row, 11).value

        if status == "duplicate":
            fill = PatternFill(
                fill_type="solid",
                fgColor="FFF2CC"
            )
        elif status == "needs_review":
            fill = PatternFill(
                fill_type="solid",
                fgColor="FCE4D6"
            )
        else:
            fill = PatternFill(
                fill_type="solid",
                fgColor="E2F0D9"
            )

        for cell in ws[row]:
            cell.fill = fill
            cell.alignment = Alignment(
                vertical="center",
                wrap_text=True
            )

    # Column widths
    widths = [25, 15, 28, 15, 12, 14, 14, 14, 18, 12, 20, 45, 12]

    for index, width in enumerate(widths, start=1):
        ws.column_dimensions[
            get_column_letter(index)
        ].width = width

    # Report formatting
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    ws.row_dimensions[1].height = 30

    # Summary sheet
    summary = wb.create_sheet("Summary")

    summary.append(["Invoice Processing Summary", "Count"])
    summary.append(["Total Scans", len(results)])
    summary.append([
        "Valid",
        sum(1 for x in results
            if x.get("validation_status") == "valid")
    ])
    summary.append([
        "Duplicates",
        sum(1 for x in results
            if x.get("processing_status") == "duplicate")
    ])
    summary.append([
        "Needs Review",
        sum(1 for x in results
            if x.get("processing_status") == "needs_review")
    ])
    summary.append([
        "Errors",
        sum(1 for x in results
            if x.get("processing_status") == "error")
    ])

    for cell in summary[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill

    summary.column_dimensions["A"].width = 30
    summary.column_dimensions["B"].width = 15

    wb.save(path)
