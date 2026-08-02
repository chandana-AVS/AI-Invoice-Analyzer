"""Utility functions for building and updating the vector index."""
import logging
from typing import Optional

from services.embeddings import chunk_text, get_embeddings_batch
from services.vector_store import add_embeddings

logger = logging.getLogger(__name__)


def index_invoice_content(
    invoice_id: str,
    user_id: str,
    extracted_text: str,
    metadata: Optional[dict] = None,
) -> int:
    """Index invoice content by generating embeddings and adding to vector store.
    
    Args:
        invoice_id: Invoice ID
        user_id: User ID
        extracted_text: Full extracted text from invoice
        metadata: Optional invoice metadata (vendor, date, amount, etc.)
    
    Returns:
        Number of embeddings added
    """
    if not extracted_text or not extracted_text.strip():
        return 0
    
    # Split into chunks
    chunks = chunk_text(extracted_text, chunk_size=500)
    if not chunks:
        return 0
    
    # Generate embeddings
    embeddings = get_embeddings_batch(chunks)
    
    # Filter out None embeddings
    valid_embeddings = [e for e in embeddings if e is not None]
    valid_chunks = [
        chunk for chunk, emb in zip(chunks, embeddings) if emb is not None
    ]
    
    if not valid_embeddings:
        logger.warning(f"No valid embeddings for invoice {invoice_id}")
        return 0
    
    # Add to vector store
    invoice_ids = [invoice_id] * len(valid_embeddings)
    try:
        add_embeddings(
            valid_embeddings,
            invoice_ids,
            valid_chunks,
            user_id,
            metadata=[metadata or {}] * len(valid_embeddings),
        )
        logger.info(f"Indexed {len(valid_embeddings)} chunks for invoice {invoice_id}")
        return len(valid_embeddings)
    except Exception as e:
        logger.error(f"Failed to index invoice {invoice_id}: {e}")
        return 0


def rebuild_user_index(
    user_id: str,
    invoices: list[dict],
) -> tuple[int, int]:
    """Rebuild the entire vector index for a user.
    
    Args:
        user_id: User ID
        invoices: List of invoice records with 'id', 'extracted_text', etc.
    
    Returns:
        Tuple of (total_embeddings_added, invoices_processed)
    """
    total_embeddings = 0
    
    for invoice in invoices:
        invoice_id = str(invoice.get("id", ""))
        extracted_text = invoice.get("extracted_text", "")
        
        if not invoice_id or not extracted_text:
            continue
        
        # Build metadata from invoice
        metadata = {
            "vendor_name": invoice.get("vendor_name"),
            "invoice_number": invoice.get("invoice_number"),
            "invoice_date": invoice.get("invoice_date"),
            "total_amount": invoice.get("total_amount"),
        }
        
        embeddings_added = index_invoice_content(
            invoice_id, user_id, extracted_text, metadata
        )
        total_embeddings += embeddings_added
    
    logger.info(
        f"Rebuilt index for {len(invoices)} invoices with "
        f"{total_embeddings} total embeddings for user {user_id}"
    )
    return (total_embeddings, len(invoices))
