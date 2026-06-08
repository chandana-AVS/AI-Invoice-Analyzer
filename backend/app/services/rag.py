"""AI search over invoices using Claude.

Anthropic has no embeddings endpoint, so instead of vector/pgvector retrieval
we leverage Claude's large context window: load the user's invoices from the
database and let Claude answer the natural-language question over them. This is
simple, accurate, and needs no embedding model for an MVP-scale dataset.
"""
import anthropic

from app.config import get_settings
from app.db import get_supabase

settings = get_settings()
client = anthropic.Anthropic(api_key=settings.anthropic_api_key, max_retries=4)

# Cap how many invoices we feed Claude in one go (keeps tokens/cost bounded).
_MAX_INVOICES = 500

_SYSTEM = (
    "You answer questions about the user's invoices using ONLY the data provided. "
    "Be concise. Show amounts in Indian Rupees (₹). If the data doesn't contain "
    "the answer, say so."
)


def search(user_id: str, question: str) -> tuple[str, list[str]]:
    """Answer a natural-language question over the user's invoices."""
    supabase = get_supabase()
    rows = (
        supabase.table("invoices")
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

    # Compact CSV-like context.
    header = "invoice_number,vendor,gstin,date,subtotal,gst,total,is_duplicate"
    lines = [header]
    for r in rows:
        lines.append(
            f"{r.get('invoice_number') or ''},{r.get('vendor_name') or ''},"
            f"{r.get('gstin') or ''},{r.get('invoice_date') or ''},"
            f"{r.get('subtotal') or ''},{r.get('gst_amount') or ''},"
            f"{r.get('total_amount') or ''},{r.get('is_duplicate')}"
        )
    context = "\n".join(lines)

    with client.messages.stream(
        model=settings.anthropic_model,
        max_tokens=1024,
        system=_SYSTEM,
        messages=[
            {
                "role": "user",
                "content": f"Invoice data (CSV):\n{context}\n\nQuestion: {question}",
            }
        ],
    ) as stream:
        response = stream.get_final_message()
    answer = next((b.text for b in response.content if b.type == "text"), "")
    matched_ids = [str(r["id"]) for r in rows]
    return (answer, matched_ids)
