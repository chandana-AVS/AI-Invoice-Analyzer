"""Invoice endpoints: upload+process, list, get, delete."""
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.auth import get_current_user_id
from app.db import get_supabase
from app.schemas import InvoiceOut, UploadResponse
from app.services import duplicates, extraction, ocr, storage

router = APIRouter(prefix="/invoices", tags=["invoices"])

_SUPPORTED = {
    "application/pdf",
    "image/jpeg",
    "image/png",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


@router.post("", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_invoice(
    file: UploadFile = File(...),
    user_id: str = Depends(get_current_user_id),
):
    """Full pipeline: store file -> extract text -> LLM extract -> dup check -> save -> embed."""
    data = await file.read()
    content_type = file.content_type or ""
    if content_type not in _SUPPORTED and not (file.filename or "").lower().endswith(
        (".pdf", ".jpg", ".jpeg", ".png", ".docx")
    ):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported file type: {content_type}",
        )

    supabase = get_supabase()

    # 1. Store the raw file.
    fhash = storage.file_hash(data)
    file_path = storage.upload_file(user_id, file.filename or "invoice", data, content_type)

    # 2. Extract text (PDF/image/docx) and 3. LLM structured extraction.
    text = ocr.extract_text(data, content_type, file.filename or "")
    effective_mime = ocr.guess_mime(content_type, file.filename or "")
    if len(text.strip()) >= ocr.SCANNED_PDF_THRESHOLD:
        # Digital PDF / DOCX with a usable text layer.
        extracted = extraction.extract_invoice(text)
    elif effective_mime in ocr.VISION_MIME_TYPES:
        # Scanned PDF or image — let Claude read the file directly (vision OCR).
        extracted = extraction.extract_invoice_from_file(data, effective_mime)
    else:
        extracted = extraction.extract_invoice(text)

    # 4. Duplicate detection against this user's existing invoices.
    existing = (
        supabase.table("invoices")
        .select("id, invoice_number, vendor_name, invoice_date, total_amount, file_hash")
        .eq("user_id", user_id)
        .execute()
        .data
        or []
    )
    verdict = duplicates.evaluate(extracted, fhash, existing)

    # 5. Persist invoice metadata.
    insert = {
        "user_id": user_id,
        "invoice_number": extracted.invoice_number,
        "vendor_name": extracted.vendor_name,
        "gstin": extracted.gstin,
        "invoice_date": str(extracted.invoice_date) if extracted.invoice_date else None,
        "subtotal": extracted.subtotal,
        "gst_amount": extracted.gst_amount,
        "total_amount": extracted.total_amount,
        "file_path": file_path,
        "file_hash": fhash,
        "is_duplicate": verdict.is_duplicate,
        "duplicate_of": str(verdict.duplicate_of) if verdict.duplicate_of else None,
        "duplicate_confidence": verdict.confidence,
    }
    saved = supabase.table("invoices").insert(insert).execute().data[0]

    return UploadResponse(
        invoice=InvoiceOut(**saved),
        extracted=extracted,
        duplicate=verdict,
        raw_text_preview=text[:500],
    )


@router.get("", response_model=list[InvoiceOut])
def list_invoices(user_id: str = Depends(get_current_user_id)):
    rows = (
        get_supabase()
        .table("invoices")
        .select("*")
        .eq("user_id", user_id)
        .order("created_at", desc=True)
        .execute()
        .data
        or []
    )
    return [InvoiceOut(**r) for r in rows]


@router.get("/{invoice_id}", response_model=InvoiceOut)
def get_invoice(invoice_id: UUID, user_id: str = Depends(get_current_user_id)):
    rows = (
        get_supabase()
        .table("invoices")
        .select("*")
        .eq("id", str(invoice_id))
        .eq("user_id", user_id)
        .execute()
        .data
    )
    if not rows:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return InvoiceOut(**rows[0])


@router.delete("/{invoice_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_invoice(invoice_id: UUID, user_id: str = Depends(get_current_user_id)):
    get_supabase().table("invoices").delete().eq("id", str(invoice_id)).eq(
        "user_id", user_id
    ).execute()
