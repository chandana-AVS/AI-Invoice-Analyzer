"""Generate embeddings using Ollama for vector-based search."""
import logging
from typing import Optional

import ollama

from app.config import get_settings

logger = logging.getLogger(__name__)


def chunk_text(text: str, chunk_size: int = 500) -> list[str]:
    """Split text into overlapping chunks for embedding.
    
    Args:
        text: Text to chunk
        chunk_size: Size of each chunk in characters
    
    Returns:
        List of text chunks
    """
    chunks = []
    for i in range(0, len(text), chunk_size):
        chunk = text[i : i + chunk_size]
        if chunk.strip():  # Skip empty chunks
            chunks.append(chunk)
    return chunks


def get_embedding(text: str) -> Optional[list[float]]:
    """Generate an embedding vector for text using Ollama.
    
    Args:
        text: Text to embed
    
    Returns:
        List of floats representing the embedding, or None on failure
    """
    if not text or not text.strip():
        return None
    
    settings = get_settings()
    try:
        response = ollama.embed(
            model=settings.ollama_embedding_model,
            input=text.strip(),
            host=settings.ollama_base_url,
        )
        return response.get("embeddings", [[]])[0] if response.get("embeddings") else None
    except Exception as e:
        logger.error(f"Failed to generate embedding: {e}")
        return None


def get_embeddings_batch(texts: list[str]) -> list[Optional[list[float]]]:
    """Generate embeddings for multiple texts.
    
    Args:
        texts: List of texts to embed
    
    Returns:
        List of embedding vectors (None for failed texts)
    """
    embeddings = []
    for text in texts:
        embeddings.append(get_embedding(text))
    return embeddings