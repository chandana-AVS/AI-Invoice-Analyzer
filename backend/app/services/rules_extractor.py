"""From-scratch, offline invoice field extraction — no external APIs, no ML.

Strategy: invoices in this corpus (restaurant tax invoices, Ola/Uber cab
receipts, etc.) label every field in plain text, e.g.::

    Invoice No.: 26ITULQO00000553
    Invoice Date: 17/05/2026
    Restaurant GSTIN: 19AAKCS3053N1ZT
    Total Value ... 366.40

So we extract by *anchoring* on those labels and reading the value that follows
(same line or the next non-empty line), plus a few format-based regexes (GSTIN
has a fixed 15-char shape; amounts follow ₹/INR; dates come in a handful of
Indian formats). This beats a model trained on ~90 samples and runs fully
offline.

Public entry point: ``extract_fields(text) -> ExtractedInvoice``.
"""
from __future__ import annotations

import re
from datetime import date

from app.schemas import ExtractedInvoice

# --------------------------------------------------------------------------- #
# Regex building blocks
# --------------------------------------------------------------------------- #

# GSTIN: 2-digit state + 10-char PAN + 1 entity digit + 'Z' + 1 check char.
# e.g. 19AAKCS3053N1ZT
_GSTIN_RE = re.compile(r"\b\d{2}[A-Z]{5}\d{4}[A-Z][0-9A-Z]Z[0-9A-Z]\b")

# Money preceded by a currency cue (₹/INR/Rs) — the strongest signal.
_MONEY_CUE_RE = re.compile(
    r"(?:₹|INR|Rs\.?|rs\.?)\s*([0-9]{1,3}(?:,[0-9]{2,3})*(?:\.[0-9]{1,2})?|[0-9]+(?:\.[0-9]{1,2})?)"
)
# A number that *looks* monetary on its own: has decimals or thousands
# separators. Bare small integers (e.g. a quantity "1") are intentionally NOT
# matched here, so we don't mistake item counts for totals.
_MONEY_PLAIN_RE = re.compile(
    r"\b([0-9]{1,3}(?:,[0-9]{2,3})+(?:\.[0-9]{1,2})?|[0-9]+\.[0-9]{1,2})\b"
)

_MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}

# Known vendors we can recognise even when the label is missing (matched against
# the document text and, as a hint, the filename).
_KNOWN_VENDORS = {
    "ola": "Ola",
    "ani technologies": "Ola",
    "uber": "Uber",
    "zomato": "Zomato",
    "eternal limited": "Zomato",
    "swiggy": "Swiggy",
    "rapido": "Rapido",
    "zepto": "Zepto",
    "blinkit": "Blinkit",
    "instamart": "Swiggy Instamart",
    "bigbasket": "BigBasket",
}

# Lines that are never a vendor name (used to filter the fallback header guess).
_NON_VENDOR_HINTS = (
    "tax invoice", "original", "invoice", "bill of supply", "order no",
    "order id", "place of supply", "date", "bill to", "ship to",
    "customer name", "ride id", "driver", "gstin", "hsn", "particulars",
    "state name", "delivery address", "legal entity",
    # OCR'd thermal-receipt header noise
    "time:", "qty", "sac", "rate", "amount", "bill no", "item",
)


# --------------------------------------------------------------------------- #
# Date parsing (offline, common Indian formats)
# --------------------------------------------------------------------------- #

def _parse_date(raw: str) -> date | None:
    """Parse the date formats seen in this corpus into a ``date`` (or None).

    Handles: 17/05/2026, 17-05-2026, 2026-05-17, '05 May, 2026', '5 May 2026'.
    Day-first is assumed for ambiguous numeric dates (Indian convention).
    """
    raw = raw.strip()

    # ISO: 2026-05-17
    m = re.search(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b", raw)
    if m:
        y, mo, d = (int(x) for x in m.groups())
        return _safe_date(y, mo, d)

    # Numeric day-first: 17/05/2026 or 17-05-26
    m = re.search(r"\b(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})\b", raw)
    if m:
        d, mo, y = (int(x) for x in m.groups())
        if y < 100:
            y += 2000
        return _safe_date(y, mo, d)

    # Worded: '05 May, 2026' / '5 May 2026' / '23rd May 2026'
    m = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3,9})[,\s]+(\d{4})\b", raw)
    if m:
        d = int(m.group(1))
        mo = _MONTHS.get(m.group(2)[:3].lower())
        y = int(m.group(3))
        if mo:
            return _safe_date(y, mo, d)

    # Worded month-first: 'May 5, 2026' / 'May 23rd 2026, 11:42 PM'
    m = re.search(r"\b([A-Za-z]{3,9})\s+(\d{1,2})(?:st|nd|rd|th)?[,\s]+(\d{4})\b", raw)
    if m:
        mo = _MONTHS.get(m.group(1)[:3].lower())
        d = int(m.group(2))
        y = int(m.group(3))
        if mo:
            return _safe_date(y, mo, d)

    return None


def _safe_date(y: int, mo: int, d: int) -> date | None:
    try:
        return date(y, mo, d)
    except ValueError:
        return None


# --------------------------------------------------------------------------- #
# Anchor helpers
# --------------------------------------------------------------------------- #

def _value_after_anchor(lines: list[str], anchors: list[str]) -> str | None:
    """Return the value following a label, trying anchors in priority order.

    Anchors are tried most-specific-first across the *whole* document, so a
    precise label like "Total Value" wins over a bare "Total" appearing earlier
    (e.g. a table header). If nothing follows the label on the same line, the
    next non-empty line is used.
    """
    for anchor in anchors:
        al = anchor.lower()
        for i, line in enumerate(lines):
            pos = line.lower().find(al)
            if pos == -1 or _glued_left(line, pos):
                continue
            after = line[pos + len(anchor):].lstrip(" :=\t-")
            if after.strip():
                return after.strip()
            for nxt in lines[i + 1:]:  # value on a following line
                if nxt.strip():
                    return nxt.strip()
    return None


def _glued_left(line: str, pos: int) -> bool:
    """True if the anchor is glued to a letter on its left, so it's really part
    of a longer word — e.g. "Total" inside "Subtotal", "Total taxes" inside ..."""
    return pos > 0 and line[pos - 1].isalpha()


def _amount_after_anchor(lines: list[str], anchors: list[str]) -> float | None:
    """Like _value_after_anchor but returns the first money value found near it.

    Anchors are tried most-specific-first across the whole document.
    """
    for anchor in anchors:
        al = anchor.lower()
        for i, line in enumerate(lines):
            pos = line.lower().find(al)
            if pos == -1 or _glued_left(line, pos):
                continue
            # same-line-after-anchor first, then the next 2 non-empty lines
            val = _first_money(line[pos + len(anchor):])
            if val is not None:
                return val
            seen = 0
            for nxt in lines[i + 1:]:
                if not nxt.strip():
                    continue
                val = _first_money(nxt)
                if val is not None:
                    return val
                seen += 1
                if seen >= 2:
                    break
    return None


def _first_money(text: str) -> float | None:
    # Prefer a currency-cued amount; else accept a decimal/thousands number.
    m = _MONEY_CUE_RE.search(text)
    if m:
        return _to_float(m.group(1))
    m = _MONEY_PLAIN_RE.search(text)
    if m:
        return _to_float(m.group(1))
    return None


def _to_float(raw: str) -> float | None:
    try:
        return float(raw.replace(",", ""))
    except (ValueError, AttributeError):
        return None


# --------------------------------------------------------------------------- #
# Field extractors
# --------------------------------------------------------------------------- #

def _looks_like_address(value: str) -> bool:
    """Heuristic: starts with a house number, or is a number+comma fragment."""
    v = value.strip()
    if not v:
        return True
    if v[0].isdigit():  # "202, Kzar...", "10, Wood Street"
        return True
    return False


def _extract_gstin(text: str) -> str | None:
    m = _GSTIN_RE.search(text)
    return m.group(0) if m else None


def _extract_vendor(lines: list[str], text: str, filename: str = "") -> str | None:
    # 1. Explicit label.
    labelled = _value_after_anchor(
        lines,
        ["Restaurant Name:", "Merchant Name:", "Vendor Name:", "Seller:",
         "Sold By:", "Billed By:", "Restaurant Name"],
    )
    if labelled:
        candidate = labelled.split("  ")[0].strip()
        # Reject address-like values and other field labels that leak into the
        # name slot when Swiggy's two-column layout scrambles the reading order
        # (e.g. "202, Kzar Corporate Hotel," or "Restaurant GSTIN:").
        if not _looks_like_address(candidate) and not any(
            h in candidate.lower() for h in _NON_VENDOR_HINTS
        ):
            return candidate

    # 2. Known brand anywhere in the document, or hinted by the filename.
    #    Word-boundary match so "ola" doesn't fire inside e.g. "Choco Lava".
    haystack = (text + " " + filename).lower()
    for needle, name in _KNOWN_VENDORS.items():
        if re.search(rf"\b{re.escape(needle)}\b", haystack):
            return name

    # 3. Fallback: first header line that actually looks like a name. Returning
    #    None is better than leaking OCR noise (e.g. "OTY", "Iua % 8 3 1 1").
    for line in lines:
        s = line.strip()
        if any(h in s.lower() for h in _NON_VENDOR_HINTS):
            continue
        if _looks_like_name(s):
            return s
    return None


def _looks_like_name(value: str) -> bool:
    """A plausible vendor/merchant name: short-ish, alphabetic, no digits."""
    s = value.strip()
    if not (4 <= len(s) <= 40) or any(c.isdigit() for c in s):
        return False
    compact = s.replace(" ", "")
    if not compact:
        return False
    alpha_ratio = sum(c.isalpha() for c in compact) / len(compact)
    return alpha_ratio >= 0.7


def _extract_invoice_number(lines: list[str], text: str) -> str | None:
    val = _value_after_anchor(
        lines,
        ["Invoice No.:", "Invoice No:", "Invoice Number:", "Invoice #",
         "Bill No.:", "Bill No:", "Bill Number:", "Invoice No", "Bill No"],
    )
    if val:
        token = val.split()[0].strip()
        # Real invoice numbers contain a digit; this rejects scrambled
        # two-column layouts that leak words like "Restaurant"/"Service".
        if any(c.isdigit() for c in token):
            return token

    # Ride/booking reference numbers used by cab apps when there's no invoice no.
    m = re.search(r"\bCRN[0-9]+\b", text)          # Ola
    if m:
        return m.group(0)
    m = re.search(r"\bRD\d{10,}\b", text)          # Rapido ride id
    if m:
        return m.group(0)
    val = _value_after_anchor(lines, ["Order ID", "Order No", "Trip ID"])
    if val:
        return val.split()[0].strip()
    return None


def _extract_date(lines: list[str], text: str) -> date | None:
    val = _value_after_anchor(
        lines,
        ["Invoice Date:", "Invoice Date", "Bill Date:", "Date of Invoice:",
         "Date:", "Order Date:"],
    )
    if val:
        d = _parse_date(val)
        if d:
            return d
    # Fallback: first parseable date anywhere.
    return _parse_date(text)


def _extract_total(lines: list[str], text: str) -> float | None:
    # Zomato/restaurant invoices state the settled grand total explicitly.
    m = re.search(r"Amount of INR\s+([0-9][0-9,]*\.?[0-9]*)\s+settled", text, re.I)
    if m:
        return _to_float(m.group(1))
    # Most specific grand-total labels first ("Invoice Total" before bare
    # "Total" so Swiggy's grand total wins over "Subtotal"/"Total taxes").
    return _amount_after_anchor(
        lines,
        ["Total Bill (rounded)", "Total Bill", "Grand Total", "Total Amount",
         "Amount Payable", "Total Payable", "Net Payable", "Selected Price",
         "Invoice Total", "Total Value", "Total (INR)", "Bill Total", "Total"],
    )


def _extract_subtotal(lines: list[str]) -> float | None:
    return _amount_after_anchor(
        lines,
        ["Sub Total", "Subtotal", "Sub-total", "Item(s) Total", "Net Value",
         "Taxable Value", "Taxable Amount", "Ride Fare"],
    )


def _extract_gst(lines: list[str], text: str) -> float | None:
    # Direct GST/tax-total label (Swiggy: "Total taxes 14.38").
    direct = _amount_after_anchor(
        lines,
        ["Total Taxes", "Total Tax", "Total GST", "GST Amount", "Tax Amount"],
    )
    if direct is not None:
        return direct
    # Else sum CGST + SGST amounts if both present.
    cgst = _amount_after_anchor(lines, ["CGST (INR)", "CGST Amount", "CGST"])
    sgst = _amount_after_anchor(lines, ["SGST (INR)", "SGST Amount", "SGST"])
    if cgst is not None and sgst is not None:
        return round(cgst + sgst, 2)
    return cgst if cgst is not None else sgst


# Matches a line that is *only* a money amount with 2 decimals, e.g. "229.00".
_NUMERIC_LINE_RE = re.compile(r"^[0-9][0-9,]*\.[0-9]{2}$")


def _numeric_block_after(lines: list[str], anchor: str) -> list[float]:
    """Return the run of pure-number lines immediately following ``anchor``.

    Zomato tax invoices print the breakdown as an unlabelled column under
    "Total Value": [net subtotal, CGST, SGST, grand total].
    """
    al = anchor.lower()
    for i, line in enumerate(lines):
        pos = line.lower().find(al)
        if pos == -1 or _glued_left(line, pos):
            continue
        values: list[float] = []
        for nxt in lines[i + 1:]:
            s = nxt.strip()
            if not s:
                continue
            if _NUMERIC_LINE_RE.match(s):
                num = _to_float(s)
                if num is not None:
                    values.append(num)
            else:
                break
        return values
    return []


def _restaurant_breakdown(lines: list[str]) -> tuple[float | None, float | None, float | None]:
    """(subtotal, gst, total) from Zomato's "Total Value" number block, if present.

    The block is [subtotal, CGST, SGST, total]; we only trust it when the parts
    add up to the total (guards against misreads).
    """
    block = _numeric_block_after(lines, "Total Value")
    if len(block) == 4:
        subtotal, cgst, sgst, total = block
        if abs((subtotal + cgst + sgst) - total) <= 1.0:  # allow rounding
            return subtotal, round(cgst + sgst, 2), total
    return None, None, None


# --------------------------------------------------------------------------- #
# Public API
# --------------------------------------------------------------------------- #

def extract_fields(text: str, filename: str = "") -> ExtractedInvoice:
    """Extract structured invoice fields from plain text (offline, rules-based).

    ``filename`` is an optional hint used only to recognise known vendors when
    the document text doesn't name them (e.g. zepto_invoice_*.pdf).
    """
    if not text or not text.strip():
        return ExtractedInvoice()

    lines = [ln.rstrip() for ln in text.splitlines()]

    subtotal = _extract_subtotal(lines)
    total = _extract_total(lines, text)
    gst = _extract_gst(lines, text)

    # Zomato prints subtotal/CGST/SGST/total as an unlabelled column. When that
    # block validates (parts sum to the total) it's the most reliable source —
    # prefer its net subtotal over a labelled "Item(s) Total" (which is gross,
    # pre-discount).
    r_sub, r_gst, r_total = _restaurant_breakdown(lines)
    if r_sub is not None:
        subtotal = r_sub
        gst = gst if gst is not None else r_gst
        total = total if total is not None else r_total

    # If GST still wasn't found but we have both totals, infer it (net vs gross).
    if gst is None and subtotal is not None and total is not None and total > subtotal:
        gst = round(total - subtotal, 2)

    return ExtractedInvoice(
        invoice_number=_extract_invoice_number(lines, text),
        vendor_name=_extract_vendor(lines, text, filename),
        gstin=_extract_gstin(text),
        invoice_date=_extract_date(lines, text),
        subtotal=subtotal,
        gst_amount=gst,
        total_amount=total,
    )
