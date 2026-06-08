"""LLM-based structured extraction using Anthropic Claude.

We do NOT train/fine-tune a model. We use prompt engineering + a forced tool
call so Claude returns a strict, validated structure every time. Claude is
multimodal, so the same model reads scanned PDFs and images directly (vision
OCR) — no Tesseract/Poppler needed.
"""
import base64

import anthropic

from app.config import get_settings
from app.schemas import ExtractedInvoice

settings = get_settings()
# Extra retries help ride out flaky networks (the SDK retries connection errors).
client = anthropic.Anthropic(api_key=settings.anthropic_api_key, max_retries=4)

_SYSTEM = (
    "You are an invoice data extractor. Extract the requested fields accurately. "
    "If a field is not present, use null — do not guess. Dates must be ISO "
    "format YYYY-MM-DD. Amounts are plain numbers without currency symbols or "
    "thousands separators. gstin is the Indian GST identification number if present."
)

# A forced tool call gives us guaranteed-structured output (no JSON parsing of prose).
_TOOL = {
    "name": "save_invoice",
    "description": "Record the structured fields extracted from an invoice.",
    "input_schema": {
        "type": "object",
        "properties": {
            "invoice_number": {"type": ["string", "null"], "description": "Invoice number / ID"},
            "vendor_name": {"type": ["string", "null"], "description": "Seller / vendor name"},
            "gstin": {"type": ["string", "null"], "description": "Indian GST number if present"},
            "invoice_date": {"type": ["string", "null"], "description": "ISO date YYYY-MM-DD"},
            "subtotal": {"type": ["number", "null"]},
            "gst_amount": {"type": ["number", "null"]},
            "total_amount": {"type": ["number", "null"]},
        },
        "required": [
            "invoice_number",
            "vendor_name",
            "gstin",
            "invoice_date",
            "subtotal",
            "gst_amount",
            "total_amount",
        ],
    },
}


def _extract(content_blocks: list) -> ExtractedInvoice:
    # Stream the response — more resilient to dropped/chunked connections when
    # the request carries a large payload (e.g. a base64 PDF).
    with client.messages.stream(
        model=settings.anthropic_model,
        max_tokens=1024,
        system=_SYSTEM,
        tools=[_TOOL],
        tool_choice={"type": "tool", "name": "save_invoice"},
        messages=[{"role": "user", "content": content_blocks}],
    ) as stream:
        response = stream.get_final_message()
    data = next((b.input for b in response.content if b.type == "tool_use"), {})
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


def extract_invoice_from_file(data: bytes, mime_type: str) -> ExtractedInvoice:
    """Extract fields directly from a PDF/image using Claude's vision (OCR).

    Used for scanned PDFs and images that have no text layer — no Tesseract.
    """
    b64 = base64.standard_b64encode(data).decode("utf-8")
    if mime_type == "application/pdf":
        media_block = {
            "type": "document",
            "source": {"type": "base64", "media_type": "application/pdf", "data": b64},
        }
    else:  # image/jpeg or image/png
        media_block = {
            "type": "image",
            "source": {"type": "base64", "media_type": mime_type, "data": b64},
        }
    return _extract(
        [media_block, {"type": "text", "text": "Extract the invoice fields from this document."}]
    )
