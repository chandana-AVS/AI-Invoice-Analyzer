"""FastAPI application entry point.

Fully offline: invoice extraction (rules + EasyOCR) and LLM-based search (Ollama)
run locally, with no external AI APIs.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routers import dashboard, invoices, search
from app.services.ollama_integration import is_ollama_available, get_available_models
from services.vector_store import get_index_stats

settings = get_settings()

app = FastAPI(
    title="AI Invoice Analyzer",
    description="Extract, store, de-duplicate and query invoices — fully offline with local LLM.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(invoices.router)
app.include_router(search.router)
app.include_router(dashboard.router)


@app.get("/health", tags=["health"])
def health():
    """Health check endpoint."""
    return {"status": "ok"}


@app.get("/health/ollama", tags=["health"])
def health_ollama():
    """Check Ollama connectivity and available models."""
    available = is_ollama_available()
    models = get_available_models() if available else []
    
    return {
        "ollama_available": available,
        "ollama_base_url": settings.ollama_base_url,
        "embedding_model": settings.ollama_embedding_model,
        "llm_model": settings.ollama_llm_model,
        "available_models": models,
        "models_found": len(models),
    }


@app.get("/health/vector-store", tags=["health"])
def health_vector_store():
    """Get vector store statistics."""
    stats = get_index_stats()
    return {
        "vector_store": stats,
        "status": "ok" if stats.get("total_embeddings", 0) > 0 else "empty",
    }
