"""LLM-based structured extraction (Azure OpenAI or Google Gemini).

We do NOT train/fine-tune a model. We use prompt engineering + a forced function
(tool) call so the model returns strict, validated structure every time.

The chat API accepts images (not PDFs) for vision, so scanned PDFs are rendered
to page images with PyMuPDF (no Tesseract/Poppler needed) and sent to a
vision-capable model (e.g. gpt-4o, or gemini-2.5-flash). The provider is chosen
in config via LLM_PROVIDER.
"""
import base64
import json

import fitz  # PyMuPDF

from app.schemas import ExtractedInvoice
from app.services.llm import get_llm

client, _MODEL = get_llm()

_SYSTEM = (
    "You are an invoice data extractor. Extract the requested fields accurately. "
    "If a field is not present, omit it — do not guess. Dates must be ISO format "
    "YYYY-MM-DD. Amounts are plain numbers without currency symbols or thousands "
    "separators. gstin is the Indian GST identification number if present."
)

# Forced function call -> guaranteed structured arguments (no JSON-in-prose parsing).
# NOTE: use single JSON types (not ["string", "null"] unions) and no `required`
# list. Azure OpenAI accepts union/nullable types, but Gemini's function-calling
# rejects them with MALFORMED_FUNCTION_CALL. Absent fields are simply omitted by
# the model and default to None on ExtractedInvoice.
_TOOL = {
    "type": "function",
    "function": {
        "name": "save_invoice",
        "description": (
            "Record the structured fields extracted from an invoice. "
            "Omit any field that is not present in the document."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "invoice_number": {"type": "string", "description": "Invoice number / ID"},
                "vendor_name": {"type": "string", "description": "Seller / vendor name"},
                "gstin": {"type": "string", "description": "Indian GST number if present"},
                "invoice_date": {"type": "string", "description": "ISO date YYYY-MM-DD"},
                "subtotal": {"type": "number"},
                "gst_amount": {"type": "number"},
                "total_amount": {"type": "number"},
            },
        },
    },
}

# Max scanned-PDF pages to render+send (bounds tokens/cost).
_MAX_PDF_PAGES = 5


def _extract(user_content) -> ExtractedInvoice:
    response = client.chat.completions.create(
        model=_MODEL,  # Azure deployment name or Gemini model
        max_tokens=2048,
        messages=[
            {"role": "system", "content": _SYSTEM},
            {"role": "user", "content": user_content},
        ],
        tools=[_TOOL],
        tool_choice={"type": "function", "function": {"name": "save_invoice"}},
    )
    tool_calls = response.choices[0].message.tool_calls or []
    if not tool_calls:
        return ExtractedInvoice()
    data = json.loads(tool_calls[0].function.arguments)
    # Normalize empty strings to None so pydantic date parsing doesn't choke.
    for key, value in list(data.items()):
        if value == "":
            data[key] = None
    return ExtractedInvoice(**data)


def extract_invoice(text: str) -> ExtractedInvoice:
    """Extract fields from already-extracted invoice text (digital PDF / DOCX)."""
    if not text.strip():
        return ExtractedInvoice()
    return _extract(
        [{"type": "text", "text": f"Extract the invoice fields from this text:\n\n{text[:20000]}"}]
    )


def _pdf_to_png_images(data: bytes) -> list[bytes]:
    """Render the first N pages of a PDF to PNG bytes (no external binaries)."""
    images: list[bytes] = []
    doc = fitz.open(stream=data, filetype="pdf")
    try:
        for page in doc[:_MAX_PDF_PAGES]:
            pix = page.get_pixmap(dpi=150)
            images.append(pix.tobytes("png"))
    finally:
        doc.close()
    return images


def extract_invoice_from_file(data: bytes, mime_type: str) -> ExtractedInvoice:
    """Extract fields from a scanned PDF or image using the vision model."""
    content: list = [{"type": "text", "text": "Extract the invoice fields from this document."}]

    if mime_type == "application/pdf":
        for png in _pdf_to_png_images(data):
            b64 = base64.standard_b64encode(png).decode("utf-8")
            content.append(
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}}
            )
    else:  # image/jpeg or image/png
        b64 = base64.standard_b64encode(data).decode("utf-8")
        content.append(
            {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{b64}"}}
        )

    return _extract(content)
