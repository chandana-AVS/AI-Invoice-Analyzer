"""Offline search over invoices — no external APIs, no LLM.

For an MVP-scale dataset we answer natural-language questions with simple,
deterministic logic:

- Keyword match the question against vendor / invoice number / GSTIN / date.
- Detect aggregate intent ("total", "how much", "sum", "count", "how many")
  and compute it over the matched rows.
- Otherwise list the matched invoices.

This is intentionally modest compared to an LLM, but it is fully offline and
predictable. The return shape (answer text + matched ids) is unchanged, so the
/search endpoint and frontend keep working.
"""
from __future__ import annotations

import re

from app.db import get_supabase

_MAX_INVOICES = 1000

# Words that don't help narrow a search (so we don't match on them).
_STOPWORDS = {
    "the", "a", "an", "of", "for", "to", "in", "on", "at", "is", "are", "was",
    "were", "how", "much", "many", "what", "which", "show", "list", "me", "my",
    "all", "total", "sum", "count", "invoice", "invoices", "spent", "spend",
    "did", "i", "and", "or", "from", "by", "with", "give", "tell",
}

_AGG_TOTAL = re.compile(r"\b(total|sum|how much|spent|spend|amount)\b", re.I)
_AGG_COUNT = re.compile(r"\b(how many|count|number of)\b", re.I)


def _rupees(value: float) -> str:
    return f"₹{value:,.2f}"


def _keywords(question: str) -> list[str]:
    tokens = re.findall(r"[A-Za-z0-9]+", question.lower())
    return [t for t in tokens if t not in _STOPWORDS and len(t) > 1]


def _row_matches(row: dict, keywords: list[str]) -> bool:
    if not keywords:
        return True  # no specific filter -> consider all rows
    haystack = " ".join(
        str(row.get(f) or "")
        for f in ("vendor_name", "invoice_number", "gstin", "invoice_date")
    ).lower()
    return any(kw in haystack for kw in keywords)


def search(user_id: str, question: str) -> tuple[str, list[str]]:
    """Answer a question over the user's invoices, fully offline."""
    rows = (
        get_supabase()
        .table("invoices")
        .select(
            "id, invoice_number, vendor_name, gstin, invoice_date, "
            "subtotal, gst_amount, total_amount, is_duplicate"
        )
        .eq("user_id", user_id)
        .order("invoice_date", desc=True)
        .limit(_MAX_INVOICES)
        .execute()
        .data
        or []
    )
    if not rows:
        return ("You have no invoices yet. Upload some to ask questions about them.", [])

    keywords = _keywords(question)
    matched = [r for r in rows if _row_matches(r, keywords)]
    ids = [str(r["id"]) for r in matched]

    if not matched:
        return (f"No invoices match {' '.join(keywords) or 'your query'}.", [])

    # Aggregate intents.
    if _AGG_COUNT.search(question):
        return (f"{len(matched)} invoice(s) match your query.", ids)

    if _AGG_TOTAL.search(question):
        total = sum(float(r.get("total_amount") or 0) for r in matched)
        gst = sum(float(r.get("gst_amount") or 0) for r in matched)
        scope = f" for {' '.join(keywords)}" if keywords else ""
        return (
            f"Total across {len(matched)} invoice(s){scope}: {_rupees(total)} "
            f"(of which GST {_rupees(gst)}).",
            ids,
        )

    # Otherwise: list the matches (cap the text for readability).
    parts = []
    for r in matched[:20]:
        parts.append(
            f"- {r.get('vendor_name') or 'Unknown'} | "
            f"{r.get('invoice_number') or 'no number'} | "
            f"{r.get('invoice_date') or 'no date'} | "
            f"{_rupees(float(r.get('total_amount') or 0))}"
        )
    more = "" if len(matched) <= 20 else f"\n…and {len(matched) - 20} more."
    return (f"Found {len(matched)} matching invoice(s):\n" + "\n".join(parts) + more, ids)
