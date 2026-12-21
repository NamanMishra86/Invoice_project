
import argparse
import logging
import sys
from pathlib import Path
from typing import Optional

from .database import InvoiceDatabase
from .extractor import extract_invoice
from .ocr import OCRError, SUPPORTED_EXTENSIONS, configure_tesseract, extract_text
from .report import write_json, write_csv, write_excel
from .validator import validate_invoice


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Invoice OCR, validation, and SQLite importer")
    parser.add_argument("--input", type=Path, default=Path("fixtures"), help="Folder containing invoice images")
    parser.add_argument("--output", type=Path, default=Path("output"), help="Report output folder")
    parser.add_argument("--database", type=Path, default=Path("invoices.db"), help="SQLite database path")
    parser.add_argument("--tesseract", type=Path, default=None, help="Optional path to tesseract.exe")
    parser.add_argument("--verbose", action="store_true", help="Enable debug logging")
    return parser


def configure_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(level=level, format="%(levelname)s: %(message)s")


def process_batch(input_dir: Path, output_dir: Path, database_path: Path) -> dict:
    logger = logging.getLogger(__name__)
    raw_output_dir = output_dir / "raw_ocr"
    results: list[dict] = []
    needs_review: list[dict] = []
    counts = {"valid": 0, "duplicate": 0, "needs_review": 0, "error": 0}

    if not input_dir.exists() or not input_dir.is_dir():
        raise OSError(f"Input folder does not exist: {input_dir}")

    database_path.parent.mkdir(parents=True, exist_ok=True)

    with InvoiceDatabase(database_path) as database:
        image_paths = sorted(
            path for path in input_dir.iterdir()
            if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS
        )

        for image_path in image_paths:
            invoice_id: Optional[int] = None
            raw_text = ""
            reasons = []

            try:
                raw_text = extract_text(image_path, raw_output_dir)

                if not raw_text.strip():
                    invoice = extract_invoice("", image_path.name)
                    status = "needs_review"
                    reasons = ["OCR returned empty text"]
                    counts["needs_review"] += 1
                else:
                    invoice = extract_invoice(raw_text, image_path.name)
                    valid, reasons = validate_invoice(invoice)

                    if not valid:
                        status = "needs_review"
                        counts["needs_review"] += 1
                    else:
                        invoice_id, duplicate = database.insert_or_find_invoice(invoice)
                        status = "duplicate" if duplicate else "valid"
                        counts[status] += 1

            except (OCRError, OSError) as exc:
                logger.error("%s", exc)
                invoice = extract_invoice("", image_path.name)
                status = "error"
                reasons = [str(exc)]
                counts["error"] += 1

            database.record_source_scan(
                source_filename=image_path.name,
                raw_ocr_text=raw_text,
                processing_status=status,
                review_reason="; ".join(reasons)
                if status in {"needs_review", "error"}
                else None,
                invoice_id=invoice_id,
            )

            result = {
                "source_filename": image_path.name,
                "extracted_fields": invoice.to_dict(),
                "validation_status": "valid"
                if status in {"valid", "duplicate"}
                else status,
                "duplicate_status": status == "duplicate",
                "processing_status": status,
                "review_reasons": reasons
                if status in {"needs_review", "error"}
                else [],
                "invoice_database_id": invoice_id,
            }

            results.append(result)

            if status in {"needs_review", "error"}:
                needs_review.append(result)

    write_json(output_dir / "results.json", results)
    write_json(output_dir / "needs_review.json", needs_review)
    write_csv(output_dir / "results.csv", results)
    write_excel(output_dir / "results.xlsx", results)
    logger.info(
        "Summary: valid=%d duplicate=%d needs_review=%d error=%d",
        counts["valid"],
        counts["duplicate"],
        counts["needs_review"],
        counts["error"],
    )

    return counts


def main(argv: Optional[list[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    configure_logging(args.verbose)
    configure_tesseract(str(args.tesseract) if args.tesseract else None)

    try:
        process_batch(args.input, args.output, args.database)
    except Exception as exc:
        logging.getLogger(__name__).critical("Fatal application error: %s", exc)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
