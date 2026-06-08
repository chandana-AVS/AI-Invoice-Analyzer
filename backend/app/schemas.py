"""Pydantic models for request/response shapes."""
from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, Field


class ExtractedInvoice(BaseModel):
    """The structured fields the LLM pulls out of an invoice's text."""

    invoice_number: str | None = None
    vendor_name: str | None = None
    gstin: str | None = None
    invoice_date: date | None = None
    subtotal: float | None = None
    gst_amount: float | None = None
    total_amount: float | None = None


class DuplicateVerdict(BaseModel):
    is_duplicate: bool = False
    confidence: float = 0.0  # 0-100
    duplicate_of: UUID | None = None
    reasons: list[str] = Field(default_factory=list)


class InvoiceOut(BaseModel):
    id: UUID
    invoice_number: str | None
    vendor_name: str | None
    gstin: str | None
    invoice_date: date | None
    subtotal: float | None
    gst_amount: float | None
    total_amount: float | None
    file_path: str | None
    is_duplicate: bool
    duplicate_of: UUID | None
    duplicate_confidence: float | None
    created_at: datetime


class UploadResponse(BaseModel):
    """Returned right after an invoice is processed."""

    invoice: InvoiceOut
    extracted: ExtractedInvoice
    duplicate: DuplicateVerdict
    raw_text_preview: str


class SearchRequest(BaseModel):
    question: str
    top_k: int = 5


class SearchResponse(BaseModel):
    answer: str
    matched_invoice_ids: list[UUID] = Field(default_factory=list)
