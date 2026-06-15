"""Ad-hoc accuracy check: run the offline rules extractor over the sample PDFs.

Usage:  python test_extract.py
Reports each PDF's extracted fields. OCR path is exercised only when --ocr is
passed (slower, needs easyocr installed).
"""
import glob
import os
import sys

import fitz  # PyMuPDF

sys.path.insert(0, os.path.dirname(__file__))
from app.services.rules_extractor import extract_fields  # noqa: E402

ROOTS = [
    r"C:\Users\102968\Downloads\pune food",
    r"C:\Users\102968\Downloads\pune travel",
    r"C:\Users\102968\Downloads\Kolkata",
]
LOOSE = r"C:\Users\102968\Downloads\*.pdf"

USE_OCR = "--ocr" in sys.argv


def pdf_text(path: str) -> str:
    doc = fitz.open(path)
    try:
        return "\n".join(p.get_text() for p in doc).strip()
    finally:
        doc.close()


def main() -> None:
    pdfs = glob.glob(LOOSE)
    for root in ROOTS:
        pdfs += glob.glob(os.path.join(root, "**", "*.pdf"), recursive=True)

    n = filled = ocr_used = 0
    field_hits = {k: 0 for k in
                  ("invoice_number", "vendor_name", "gstin", "invoice_date",
                   "subtotal", "gst_amount", "total_amount")}

    for path in sorted(pdfs):
        text = pdf_text(path)
        if len(text) < 50 and USE_OCR:
            from app.services.local_ocr import ocr_pdf_bytes
            with open(path, "rb") as fh:
                text = ocr_pdf_bytes(fh.read())
            ocr_used += 1
        src = "OCR " if len(pdf_text(path)) < 50 else "TEXT"
        inv = extract_fields(text, os.path.basename(path))
        n += 1
        got = inv.model_dump()
        if any(v is not None for v in got.values()):
            filled += 1
        for k in field_hits:
            if got[k] is not None:
                field_hits[k] += 1
        print(f"[{src}] {os.path.basename(path)[:42]:42} | "
              f"no={str(got['invoice_number'])[:18]:18} "
              f"vend={str(got['vendor_name'])[:16]:16} "
              f"gst={'Y' if got['gstin'] else '-'} "
              f"date={got['invoice_date']} "
              f"tot={got['total_amount']}")

    print("\n" + "=" * 70)
    print(f"PDFs processed: {n}  (OCR used on {ocr_used})")
    print(f"At least one field extracted: {filled}/{n}")
    print("Per-field fill rate:")
    for k, v in field_hits.items():
        print(f"  {k:16}: {v}/{n}")


if __name__ == "__main__":
    main()
