# Invoice Reader

This is a small Python program that reads invoice pictures and saves the information it can understand.

It uses OCR (optical character recognition) to read the words in an image. It then checks the invoice details and saves correct invoices in a local SQLite database. If something is missing or does not add up, the program puts that invoice in a review report instead.

## What the program does

For each image, the program:

1. Opens the image.
2. Uses Tesseract to read the text.
3. Saves the original OCR text in `output/raw_ocr/`.
4. Looks for the invoice number, vendor, date, currency, subtotal, tax, and total.
5. Checks that required details are present and that subtotal plus tax equals total.
6. Saves valid invoices in `invoices.db`.
7. Saves a scan record for every image, including duplicates and images needing review.
8. Creates JSON, CSV, and Excel reports.

The program does not fill in missing information. Check the review report when it cannot read something confidently.

## Before you start

You need:

- Windows and PowerShell
- Python (3.10 or newer; Python 3.11 or 3.12 is recommended)
- Tesseract OCR

Open the project folder in VS Code. In VS Code, choose **Terminal > New Terminal**. The terminal should be in the project folder. If it is not, run:

```powershell
cd C:\Users\naman\Desktop\Invoice_project
```

## Step 1: Create a Python environment

This keeps the packages for this project separate from other Python projects on your computer.

For Python 3.12:

```powershell
py -3.12 -m venv .venv
```

If you do not have Python 3.12, see which versions are installed with `py -0p`, then replace `3.12` with an installed version, such as `3.13`.

You can activate the environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell prevents activation, you can still run the project using `.\.venv\Scripts\python.exe` in the commands below.

## Step 2: Install Python packages

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

These packages provide image reading, OCR support, Excel reports, and tests.

## Step 3: Install and check Tesseract

Install Tesseract with Windows Package Manager:

```powershell
winget install --id UB-Mannheim.TesseractOCR -e
```

Close and reopen the VS Code terminal after installation. Then check Tesseract:

```powershell
tesseract --version
```

If the command is not found, check the usual install location:

```powershell
& "C:\Program Files\Tesseract-OCR\tesseract.exe" --version
```

When running the app, pass Tesseract's full path with `--tesseract` as shown in Step 5.

## Step 4: Add invoice pictures

Put invoice images in the `fixtures` folder. The supplied sample files are:

- `invoice-101.png`
- `invoice-102.png`
- `invoice-101-copy.png`
- `invoice-103-review.png`

If you need to download the samples again, run:

```powershell
$base = "https://thenightmarketer.com/client/hiring/fixtures"
@("invoice-101.png", "invoice-102.png", "invoice-101-copy.png", "invoice-103-review.png") |
    ForEach-Object { curl.exe -L --fail "$base/$_" -o "fixtures\$_" }
```

You can add your own PNG, JPG, JPEG, BMP, TIFF, or WebP images to the same folder.

## Step 5: Run the program

Run this from the project folder:

```powershell
.\.venv\Scripts\python.exe -m src.main --input fixtures --output output --tesseract "C:\Program Files\Tesseract-OCR\tesseract.exe"
```

To see more detailed log messages, add `--verbose`:

```powershell
.\.venv\Scripts\python.exe -m src.main --input fixtures --output output --tesseract "C:\Program Files\Tesseract-OCR\tesseract.exe" --verbose
```

The `--verbose` option belongs to this Python program, not to Tesseract. Do not start the app by running `tesseract.exe --verbose`; that only runs the OCR engine itself.

Other useful options:

```powershell
.\.venv\Scripts\python.exe -m src.main --help
```

The app prints a summary with counts for valid invoices, duplicates, items needing review, and errors. If one image fails, it records the error and continues with the other images.

## Step 6: Read the results

After running the program, look in the `output` folder:

- `results.json` — details and status for every image.
- `needs_review.json` — images with missing, unclear, invalid, or failed data.
- `results.csv` — the results in a spreadsheet-friendly format.
- `results.xlsx` — the results in an Excel workbook.
- `raw_ocr/` — one text file per image, containing the text Tesseract read.

In VS Code, click a report to open it. For the Excel report, open `results.xlsx` in Excel or another spreadsheet program.

## Step 7: Understand the database and duplicates

The program creates `invoices.db` in the project folder.

It has two tables:

- `invoices` stores invoices that pass validation.
- `source_scans` stores a record for every image, its OCR text, and its processing status.

An invoice is considered a duplicate when the same vendor and invoice number have already been saved. The invoice is not added a second time, but the new image is still saved as another source scan and linked to the existing invoice.

The project assumes an invoice number is unique for each vendor.

## Step 8: Run the tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

The tests check field extraction, invoice validation, amount arithmetic, incomplete invoices, and duplicate handling. They use sample text and do not need Tesseract to run.

## How validation works

An invoice is saved as valid only when it has an invoice number, vendor, valid date, currency, subtotal, tax, and total. The date is saved in `YYYY-MM-DD` format.

Money is handled with Python `Decimal`, not floating-point numbers. The program checks that subtotal plus tax equals total. It allows a difference of up to `0.01` for rounding. Missing details or larger differences are sent to `needs_review.json` and are not added to the valid invoices table.

## Project files

- `src/main.py` runs the command-line program.
- `src/ocr.py` opens images and uses Tesseract.
- `src/extractor.py` finds invoice details in the OCR text.
- `src/validator.py` checks the extracted details.
- `src/database.py` creates and writes to the SQLite database.
- `src/models.py` defines the invoice data structure.
- `src/report.py` creates the JSON, CSV, and Excel reports.
- `tests/` contains automated tests.
- `fixtures/` contains input images.
- `output/` contains reports and saved OCR text.

## What to know about accuracy

OCR reads pixels, so blurry, tilted, handwritten, or unusual invoices may not be read correctly. The extraction rules are designed for common invoice layouts, not every possible design. Always check `needs_review.json` before relying on the results.

To add human correction, review or edit the extracted fields before the validation step in `src/main.py`. To add OCR retries, update the image processing flow in `src/ocr.py` or `src/main.py`.
