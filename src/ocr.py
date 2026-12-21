import logging
from pathlib import Path
from typing import Optional

from PIL import Image, ImageOps
import pytesseract

logger = logging.getLogger(__name__)

SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp"}

# Configure the Tesseract OCR executable for Windows
TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH


class OCRError(RuntimeError):
    """Raised for a fatal OCR engine or image failure."""


def configure_tesseract(tesseract_cmd: Optional[str] = None) -> None:
    """Configure the Tesseract executable path."""
    if tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
    else:
        pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH


def preprocess_image(image: Image.Image) -> Image.Image:
    """Create a simple grayscale and thresholded copy."""
    gray = ImageOps.grayscale(image)
    return gray.point(lambda pixel: 255 if pixel > 180 else 0)


def extract_text(image_path: Path, raw_output_dir: Path) -> str:
    """Load, preprocess, OCR, and save raw text for one image."""
    raw_output_dir.mkdir(parents=True, exist_ok=True)
    raw_text_path = raw_output_dir / f"{image_path.stem}.txt"

    try:
        with Image.open(image_path) as image:
            image.load()
            processed = preprocess_image(image)
            text = pytesseract.image_to_string(processed)

    except (OSError, pytesseract.TesseractError) as exc:
        raise OCRError(
            f"Could not OCR '{image_path.name}': {exc}"
        ) from exc

    raw_text_path.write_text(text, encoding="utf-8")

    if not text.strip():
        logger.warning("OCR returned no text for %s", image_path.name)

    return text