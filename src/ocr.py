"""PDF text extraction with an OCR fallback for scanned pages."""

import io
import logging
from typing import List

import pytesseract
from PIL import Image
from PyPDF2 import PageObject, PdfReader

from src.utils import clean_text, setup_logging

setup_logging()
logger = logging.getLogger(__name__)


def extract_pages(file_path: str) -> List[str]:
    """Return the cleaned text of every PDF page, in order.

    `pages[0]` is page 1; a page with no readable text stays in the list as an
    empty string so page numbers never shift. Pages without a text layer are
    run through OCR.
    """
    pages = []
    with open(file_path, "rb") as pdf_file:
        for page_number, page in enumerate(PdfReader(pdf_file).pages, start=1):
            try:
                page_text = page.extract_text()
            except Exception as exc:
                logger.warning("Could not read page %s of %s: %s", page_number, file_path, exc)
                page_text = ""

            if page_text and page_text.strip():
                pages.append(clean_text(page_text))
            else:
                logger.info("No text layer on page %s; running OCR", page_number)
                pages.append(clean_text(ocr_page(page)))

    logger.info(
        "Extracted %s pages (%s characters) from %s",
        len(pages),
        sum(len(page) for page in pages),
        file_path,
    )
    return pages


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
