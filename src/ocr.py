"""PDF text extraction with an OCR fallback for scanned pages."""

import io
import logging

import pytesseract
from PIL import Image
from PyPDF2 import PageObject, PdfReader

from src.utils import clean_text, setup_logging

setup_logging()
logger = logging.getLogger(__name__)


def extract_text(file_path: str) -> str:
    """Return the cleaned text of a PDF, using OCR on pages without a text layer."""
    pages = []
    with open(file_path, "rb") as pdf_file:
        for page_number, page in enumerate(PdfReader(pdf_file).pages):
            try:
                page_text = page.extract_text()
            except Exception as exc:
                logger.warning("Could not read page %s of %s: %s", page_number, file_path, exc)
                page_text = ""

            if page_text and page_text.strip():
                pages.append(page_text)
            else:
                logger.info("No text layer on page %s; running OCR", page_number)
                pages.append(ocr_page(page))

    text = clean_text("\n".join(pages))
    logger.info("Extracted %s characters from %s", len(text), file_path)
    return text


def ocr_page(page: PageObject) -> str:
    """OCR every embedded image on one PDF page."""
    text = []
    for image_file in page.images:
        try:
            image = Image.open(io.BytesIO(image_file.data))
            text.append(pytesseract.image_to_string(image))
        except Exception as exc:
            logger.warning("OCR failed on an image: %s", exc)
    return "\n".join(text)
