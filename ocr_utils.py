from pathlib import Path
import io

import pymupdf
import pytesseract
from PIL import Image

TESSERACT_PATH = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")

if TESSERACT_PATH.exists():
    pytesseract.pytesseract.tesseract_cmd = str(TESSERACT_PATH)


def extract_pdf_text(pdf_path, language="eng", dpi=200):
    pdf_path = Path(pdf_path)

    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    with pymupdf.open(pdf_path) as document:
        return _extract_pdf_pages(document, language, dpi)


def _extract_pdf_pages(document, language, dpi):
    extracted_pages = []

    for page_number, page in enumerate(document, start=1):
        text = page.get_text("text").strip()

        if len(text) < 30:
            pixmap = page.get_pixmap(dpi=dpi, alpha=False)
            image = Image.open(io.BytesIO(pixmap.tobytes("png")))

            ocr_text = pytesseract.image_to_string(
                image, lang=language, config="--oem 3 --psm 6"
            ).strip()

            if len(ocr_text) > len(text):
                text = ocr_text

        extracted_pages.append(f"--- Page {page_number} ---\n{text}")

    return "\n\n".join(extracted_pages)


def extract_uploaded_document_text(uploaded_file, language="eng", dpi=200):
    filename = uploaded_file.name
    extension = Path(filename).suffix.lower()
    file_bytes = uploaded_file.getvalue()

    if extension == ".pdf":
        with pymupdf.open(stream=file_bytes, filetype="pdf") as document:
            return _extract_pdf_pages(document, language, dpi)

    if extension in (".png", ".jpg", ".jpeg"):
        image = Image.open(io.BytesIO(file_bytes))
        return pytesseract.image_to_string(
            image, lang=language, config="--oem 3 --psm 6"
        ).strip()

    raise ValueError("Unsupported document format.")

def calculate_document_hash(uploaded_file):
    """Return the SHA-256 fingerprint of an uploaded document."""
    import hashlib

    file_bytes = uploaded_file.getvalue()
    return hashlib.sha256(file_bytes).hexdigest()
