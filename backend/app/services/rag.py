"""LLM-based search over invoices using Ollama embeddings and vector similarity.

Strategy:
- Generate embeddings for invoice summaries using Ollama
- Store embeddings in FAISS for fast similarity search
- Use Ollama LLM to generate natural language answers based on matched invoices
- Fully offline: Ollama runs locally, no external APIs
"""
from __future__ import annotations

import logging
from typing import Optional

from app.db import get_supabase
from app.services.ollama_integration import generate_search_answer, is_ollama_available
from services.embeddings import get_embedding
from services.vector_store import search as vector_search

logger = logging.getLogger(__name__)

_MAX_INVOICES = 1000


def _rupees(value: float) -> str:
    """Format value as Indian Rupees."""
    return f"₹{value:,.2f}"


def _invoice_summary(invoice: dict) -> str:
    """Create a text summary of an invoice for embedding and search."""
    parts = []
    
    if vendor := invoice.get("vendor_name"):
        parts.append(f"Vendor: {vendor}")
    if inv_num := invoice.get("invoice_number"):
        parts.append(f"Invoice Number: {inv_num}")
    if date := invoice.get("invoice_date"):
        parts.append(f"Date: {date}")
    if gstin := invoice.get("gstin"):
        parts.append(f"GSTIN: {gstin}")
    if amount := invoice.get("total_amount"):
        parts.append(f"Total: {_rupees(float(amount))}")
    if gst := invoice.get("gst_amount"):
        parts.append(f"GST: {_rupees(float(gst))}")
    
    return " | ".join(parts) if parts else "Invoice"


def search(user_id: str, question: str) -> tuple[str, list[str]]:
    """Search invoices using LLM-based vector similarity search.
    
    Falls back to basic listing if Ollama is unavailable.
    
    Args:
        user_id: User ID to filter invoices
        question: Natural language question
    
    Returns:
        Tuple of (answer_text, matched_invoice_ids)
    """
    # Fetch user's invoices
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
    
    # Check if Ollama is available
    if not is_ollama_available():
        logger.warning("Ollama not available, falling back to basic listing")
        return _fallback_search(rows, question)
    
    # Generate embedding for the question
    question_embedding = get_embedding(question)
    if not question_embedding:
        logger.warning("Failed to generate embedding for question, falling back")
        return _fallback_search(rows, question)
    
    # Search vector store for similar invoices
    # Note: In production, you'd want to build and persist the index during upload
    results = vector_search(question_embedding, user_id, k=20)
    
    if not results:
        logger.info(f"No vector search results for user {user_id}, falling back to listing")
        return _fallback_search(rows, question)
    
    # Get matched invoice IDs
    matched_ids = [r["invoice_id"] for r in results]
    matched_invoices = [inv for inv in rows if str(inv["id"]) in matched_ids]
    
    if not matched_invoices:
        return ("No invoices matched your query.", [])
    
    # Generate LLM answer
    answer = generate_search_answer(question, matched_invoices)
    
    return (answer, [str(inv["id"]) for inv in matched_invoices])


def _fallback_search(rows: list[dict], question: str) -> tuple[str, list[str]]:
    """Fallback search when Ollama is unavailable (basic keyword + listing)."""
    import re
    
    # Basic keyword matching
    keywords_pattern = r"\\b(" + question.lower() + r")\\b"
    matched = []
    
    for row in rows:
        haystack = " ".join(
            str(row.get(f) or "")
            for f in ("vendor_name", "invoice_number", "gstin", "invoice_date")
        ).lower()
        
        if any(keyword in haystack for keyword in question.lower().split()):
            matched.append(row)
    
    if not matched:
        matched = rows[:20]  # Return recent if nothing matches
    
    # List the matches
    parts = []
    for r in matched[:20]:
        parts.append(
            f"- {r.get('vendor_name') or 'Unknown'} | "
            f"{r.get('invoice_number') or 'no number'} | "
            f"{r.get('invoice_date') or 'no date'} | "
            f"{_rupees(float(r.get('total_amount') or 0))}"
        )
    
    more = "" if len(matched) <= 20 else f"\n…and {len(matched) - 20} more."
    return (
        f"(Ollama unavailable) Found {len(matched)} invoices:\n" + "\n".join(parts) + more,
        [str(r["id"]) for r in matched],
    )
