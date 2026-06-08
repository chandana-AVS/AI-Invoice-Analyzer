"""Duplicate / fraud detection.

Scored (not boolean): we combine several signals into a confidence score and
flag anything over a threshold. Compares the new invoice against the user's
existing invoices already in the database.
"""
from uuid import UUID

from rapidfuzz import fuzz

from app.schemas import DuplicateVerdict, ExtractedInvoice

_FLAG_THRESHOLD = 70.0  # confidence above this -> flagged as duplicate
_VENDOR_SIMILARITY_MIN = 85  # rapidfuzz ratio to consider vendors "similar"


def _amounts_match(a: float | None, b: float | None) -> bool:
    if a is None or b is None:
        return False
    return abs(a - b) < 0.01


def evaluate(
    new: ExtractedInvoice,
    file_hash: str | None,
    existing: list[dict],
) -> DuplicateVerdict:
    """Compare `new` against `existing` rows; return the strongest verdict.

    `existing` rows are dicts from the DB with keys: id, invoice_number,
    vendor_name, invoice_date, total_amount, file_hash.
    """
    best = DuplicateVerdict()

    for row in existing:
        confidence = 0.0
        reasons: list[str] = []

        # Exact re-upload of the same file.
        if file_hash and row.get("file_hash") == file_hash:
            confidence = max(confidence, 100.0)
            reasons.append("Identical file re-uploaded")

        same_vendor = bool(
            new.vendor_name
            and row.get("vendor_name")
            and fuzz.ratio(new.vendor_name.lower(), row["vendor_name"].lower())
            >= _VENDOR_SIMILARITY_MIN
        )

        # Same invoice number + same vendor.
        if (
            new.invoice_number
            and row.get("invoice_number")
            and new.invoice_number.strip().lower()
            == str(row["invoice_number"]).strip().lower()
            and same_vendor
        ):
            confidence = max(confidence, 95.0)
            reasons.append("Same invoice number and vendor")

        # Same amount + same date + same vendor.
        date_match = (
            new.invoice_date
            and row.get("invoice_date")
            and str(new.invoice_date) == str(row["invoice_date"])
        )
        if _amounts_match(new.total_amount, row.get("total_amount")):
            if date_match and same_vendor:
                confidence = max(confidence, 90.0)
                reasons.append("Same amount, date, and vendor")
            elif same_vendor:
                confidence = max(confidence, 75.0)
                reasons.append("Similar vendor and identical amount")

        if confidence > best.confidence:
            best = DuplicateVerdict(
                is_duplicate=confidence >= _FLAG_THRESHOLD,
                confidence=confidence,
                duplicate_of=UUID(str(row["id"])),
                reasons=reasons,
            )

    return best


def fraud_flags(inv: ExtractedInvoice) -> list[str]:
    """Cheap sanity checks that hint at tampering/errors."""
    flags: list[str] = []
    if (
        inv.subtotal is not None
        and inv.gst_amount is not None
        and inv.total_amount is not None
    ):
        expected = round(inv.subtotal + inv.gst_amount, 2)
        if abs(expected - inv.total_amount) > 1.0:
            flags.append(
                f"GST mismatch: subtotal + GST = {expected}, "
                f"but total = {inv.total_amount}"
            )
    return flags
