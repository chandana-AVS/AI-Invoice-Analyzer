"""FastAPI application entry point.

Fully offline: invoice extraction and search run locally (rules + EasyOCR),
with no external AI APIs.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routers import dashboard, invoices, search

settings = get_settings()

app = FastAPI(
    title="AI Invoice Analyzer",
    description="Extract, store, de-duplicate and query invoices — fully offline.",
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
    return {"status": "ok"}
