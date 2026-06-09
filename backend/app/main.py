"""FastAPI application entry point."""
import openai
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.routers import dashboard, invoices, search

settings = get_settings()

app = FastAPI(
    title="AI Invoice Analyzer",
    description="Extract, store, de-duplicate and query invoices with Claude.",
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


# --- Friendly Azure OpenAI error handling (instead of raw 500 stack traces) ---
@app.exception_handler(openai.RateLimitError)
async def rate_limited(_: Request, exc: openai.RateLimitError):
    return JSONResponse(
        status_code=429,
        content={
            "detail": (
                "Azure OpenAI rate limit / quota exceeded. Check your deployment's "
                "quota (TPM) in Azure, or try again shortly."
            )
        },
    )


@app.exception_handler(openai.AuthenticationError)
async def bad_key(_: Request, exc: openai.AuthenticationError):
    return JSONResponse(
        status_code=401,
        content={"detail": "Invalid Azure OpenAI key or endpoint (check AZURE_OPENAI_*)."},
    )


@app.exception_handler(openai.NotFoundError)
async def not_found(_: Request, exc: openai.NotFoundError):
    return JSONResponse(
        status_code=404,
        content={
            "detail": (
                "Azure deployment not found. AZURE_OPENAI_DEPLOYMENT must match the "
                "deployment name you created in Azure (not the base model name)."
            )
        },
    )


@app.exception_handler(openai.APIStatusError)
async def openai_error(_: Request, exc: openai.APIStatusError):
    return JSONResponse(
        status_code=502,
        content={"detail": f"Azure OpenAI error: {getattr(exc, 'message', str(exc))}"},
    )


# APITimeoutError is a subclass of APIConnectionError, so this covers both.
@app.exception_handler(openai.APIConnectionError)
async def openai_unreachable(_: Request, exc: openai.APIConnectionError):
    return JSONResponse(
        status_code=503,
        content={
            "detail": (
                "Couldn't reach Azure OpenAI (network/connection error). Check your "
                "AZURE_OPENAI_ENDPOINT, internet, VPN, or firewall, then retry."
            )
        },
    )


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok"}
