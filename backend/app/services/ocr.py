"""Multi-format text extraction (no external binaries required).

Strategy:
- Digital PDF (has a text layer) -> pdfplumber text.
- DOCX -> python-docx text.
- Scanned PDF / images -> NO text here; the caller sends the raw file to
  Claude's multimodal model (see extraction.extract_invoice_from_file), which
  does OCR + extraction in one step. This avoids needing Tesseract/Poppler.

`extract_text` returns the best plain text it can WITHOUT external binaries.
If it returns "" (or very little), the caller should fall back to vision.
"""
import io

import pdfplumber
from docx import Document

# Minimum chars before we trust a PDF's text layer; below this -> use vision.
SCANNED_PDF_THRESHOLD = 50

# Mime types Claude can read directly as a file (vision fallback).
VISION_MIME_TYPES = {"application/pdf", "image/jpeg", "image/png"}

_EXT_TO_MIME = {
    ".pdf": "application/pdf",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


def guess_mime(mime_type: str, filename: str) -> str:
    """Return a usable mime type, inferring from the extension if needed."""
    if mime_type:
        return mime_type.lower()
    name = filename.lower()
    for ext, mime in _EXT_TO_MIME.items():
        if name.endswith(ext):
            return mime
    return ""


def _read_pdf_text(data: bytes) -> str:
    text_parts: list[str] = []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for page in pdf.pages:
            text_parts.append(page.extract_text() or "")
    return "\n".join(text_parts).strip()


def _read_docx(data: bytes) -> str:
    document = Document(io.BytesIO(data))
    paragraphs = [p.text for p in document.paragraphs]
    for table in document.tables:  # invoices are often laid out as tables
        for row in table.rows:
            paragraphs.extend(cell.text for cell in row.cells)
    return "\n".join(paragraphs).strip()


def extract_text(data: bytes, mime_type: str, filename: str = "") -> str:
    """Best-effort text extraction without external binaries.

    Returns "" for images and scanned PDFs (caller falls back to vision).
    Raises ValueError for genuinely unsupported types.
    """
    mime = guess_mime(mime_type, filename)

    if mime == "application/pdf":
        return _read_pdf_text(data)  # may be "" for scanned PDFs

    if mime in ("image/jpeg", "image/png"):
        return ""  # images have no text layer; use vision

    if mime == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
        return _read_docx(data)

    raise ValueError(f"Unsupported file type: mime={mime_type!r} name={filename!r}")
