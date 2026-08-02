"""Vector store for invoice embeddings using FAISS.

Stores embeddings in memory (FAISS) and provides similarity search.
In production, consider a persistent vector DB like Qdrant or Milvus.
"""
import json
import logging
from typing import Optional

import faiss
import numpy as np

logger = logging.getLogger(__name__)

# Global FAISS index (in-memory)
# Structure: {index_id: embedding_vector}
_INDEX: Optional[faiss.IndexFlatL2] = None
_METADATA: dict[int, dict] = {}  # Maps index_id -> {invoice_id, user_id, chunk_text, ...}
_NEXT_ID = 0


def initialize_index(dimension: int = 384) -> None:
    """Initialize FAISS index for embeddings.
    
    Args:
        dimension: Embedding vector dimension (default 384 for nomic-embed-text)
    """
    global _INDEX
    _INDEX = faiss.IndexFlatL2(dimension)
    logger.info(f"FAISS index initialized with dimension {dimension}")


def add_embeddings(
    embeddings: list[list[float]],
    invoice_ids: list[str],
    chunk_texts: list[str],
    user_id: str,
    metadata: Optional[list[dict]] = None,
) -> list[int]:
    """Add embeddings to the index.
    
    Args:
        embeddings: List of embedding vectors
        invoice_ids: List of invoice IDs corresponding to embeddings
        chunk_texts: List of text chunks corresponding to embeddings
        user_id: User ID for multi-tenancy
        metadata: Optional additional metadata for each embedding
    
    Returns:
        List of index IDs assigned to the embeddings
    """
    global _INDEX, _NEXT_ID
    
    if not _INDEX:
        initialize_index(len(embeddings[0]) if embeddings else 384)
    
    valid_embeddings = []
    valid_indices = []
    index_ids = []
    
    for i, (emb, inv_id, chunk_text) in enumerate(zip(embeddings, invoice_ids, chunk_texts)):
        if emb is None:
            logger.warning(f"Skipping None embedding for invoice {inv_id}")
            continue
        
        valid_embeddings.append(emb)
        valid_indices.append(i)
        
        # Store metadata
        idx_id = _NEXT_ID
        _METADATA[idx_id] = {
            "invoice_id": inv_id,
            "user_id": user_id,
            "chunk_text": chunk_text,
            "metadata": metadata[i] if metadata and i < len(metadata) else {},
        }
        index_ids.append(idx_id)
        _NEXT_ID += 1
    
    if valid_embeddings:
        _INDEX.add(np.array(valid_embeddings, dtype=np.float32))
        logger.info(f"Added {len(valid_embeddings)} embeddings to index")
    
    return index_ids


def search(
    query_embedding: list[float],
    user_id: str,
    k: int = 10,
) -> list[dict]:
    """Search for similar invoices using vector similarity.
    
    Args:
        query_embedding: Query embedding vector
        user_id: User ID to filter results
        k: Number of results to return
    
    Returns:
        List of matched invoice results with metadata
    """
    if not _INDEX or _INDEX.ntotal == 0:
        return []
    
    query_vector = np.array([query_embedding], dtype=np.float32)
    distances, indices = _INDEX.search(query_vector, min(k, _INDEX.ntotal))
    
    results = []
    for dist, idx in zip(distances[0], indices[0]):
        if idx == -1:  # Invalid index
            continue
        
        metadata = _METADATA.get(int(idx), {})
        
        # Filter by user_id for security
        if metadata.get("user_id") != user_id:
            continue
        
        results.append({
            "index_id": int(idx),
            "distance": float(dist),
            "similarity": 1 / (1 + float(dist)),  # Convert distance to similarity
            "invoice_id": metadata.get("invoice_id"),
            "chunk_text": metadata.get("chunk_text"),
            "metadata": metadata.get("metadata", {}),
        })
    
    return results


def clear_user_embeddings(user_id: str) -> int:
    """Clear all embeddings for a user.
    
    Args:
        user_id: User ID
    
    Returns:
        Number of embeddings removed
    """
    global _METADATA
    
    user_indices = [
        idx for idx, meta in _METADATA.items()
        if meta.get("user_id") == user_id
    ]
    
    for idx in user_indices:
        del _METADATA[idx]
    
    # Note: FAISS doesn't support deletion, so we'd need to rebuild
    # For now, metadata is cleared; in production use a persistent DB
    logger.info(f"Cleared metadata for {len(user_indices)} embeddings for user {user_id}")
    
    return len(user_indices)


def get_index_stats() -> dict:
    """Get statistics about the vector index."""
    return {
        "total_embeddings": _INDEX.ntotal if _INDEX else 0,
        "total_metadata_entries": len(_METADATA),
        "embedding_dimension": _INDEX.d if _INDEX else 0,
    }