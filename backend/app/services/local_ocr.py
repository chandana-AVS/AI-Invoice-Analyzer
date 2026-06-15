"""Offline OCR for scanned PDFs and images using EasyOCR (no external binaries).

EasyOCR is pure-Python (PyTorch under the hood) and runs fully offline once its
model weights are downloaded on first use. We render PDF pages to images with
PyMuPDF and feed each page to EasyOCR, then join the recognised lines.

The Reader is expensive to construct (loads neural weights), so it is created
lazily and cached for the process lifetime.
"""
from __future__ import annotations

import io
import re

import fitz  # PyMuPDF
import numpy as np
from PIL import Image

# OCR often splits decimals with spaces ("300 . 00", "300. 00"). Re-join them so
# the downstream money regexes see "300.00".
_SPACED_DECIMAL_RE = re.compile(r"(\d)\s*\.\s*(\d{2})\b")


def _normalize_ocr(text: str) -> str:
    return _SPACED_DECIMAL_RE.sub(r"\1.\2", text)

# Languages to recognise. English covers these invoices; add e.g. 'hi' if needed.
_LANGS = ["en"]

# Max pages to OCR per PDF (bounds runtime).
_MAX_PDF_PAGES = 5

# Render DPI — higher = more accurate OCR but slower.
_RENDER_DPI = 200

_reader = None


def _get_reader():
    """Lazily build and cache the EasyOCR Reader (CPU by default)."""
    global _reader
    if _reader is None:
        import easyocr  # imported lazily so the app starts without torch loaded

        _reader = easyocr.Reader(_LANGS, gpu=False)
    return _reader


def _ocr_image_array(arr: np.ndarray) -> str:
    """Run OCR on a single image array, returning recognised text (one line each)."""
    # detail=0 -> list[str]; paragraph keeps reading order roughly top-to-bottom.
    results = _get_reader().readtext(arr, detail=0, paragraph=True)
    return _normalize_ocr("\n".join(results))


def ocr_image_bytes(data: bytes) -> str:
    """OCR a JPEG/PNG image given as raw bytes."""
    image = Image.open(io.BytesIO(data)).convert("RGB")
    return _ocr_image_array(np.array(image))


def ocr_pdf_bytes(data: bytes) -> str:
    """Render a (scanned) PDF to images and OCR each page."""
    parts: list[str] = []
    doc = fitz.open(stream=data, filetype="pdf")
    try:
        for page in doc[:_MAX_PDF_PAGES]:
            pix = page.get_pixmap(dpi=_RENDER_DPI)
            image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            parts.append(_ocr_image_array(np.array(image)))
    finally:
        doc.close()
    return "\n".join(parts).strip()


def ocr_file(data: bytes, mime_type: str) -> str:
    """OCR a scanned PDF or image and return the recognised plain text."""
    if mime_type == "application/pdf":
        return ocr_pdf_bytes(data)
    return ocr_image_bytes(data)  # image/jpeg or image/png
