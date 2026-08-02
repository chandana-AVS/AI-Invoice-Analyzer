"""Backend services for vector search and embeddings."""

from .embeddings import chunk_text, get_embedding, get_embeddings_batch
from .index_utils import index_invoice_content, rebuild_user_index
from .vector_store import (
    initialize_index,
    add_embeddings,
    search,
    clear_user_embeddings,
    get_index_stats,
)

__all__ = [
    "chunk_text",
    "get_embedding",
    "get_embeddings_batch",
    "index_invoice_content",
    "rebuild_user_index",
    "initialize_index",
    "add_embeddings",
    "search",
    "clear_user_embeddings",
    "get_index_stats",
]
